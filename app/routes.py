import csv
import io
import random
import sys

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import or_

from .extensions import db
from .forms import DatasetTestForm
from .inference import EmailPredictor, ModelArtifactsMissing
from .models import DatasetEvaluation, Detection

main_bp = Blueprint("main", __name__)


@main_bp.before_app_request
def clear_legacy_large_session_payload():
    if "dataset_result" in session:
        session.pop("dataset_result", None)
        session.modified = True


def allow_large_csv_fields():
    limit = sys.maxsize
    while True:
        try:
            csv.field_size_limit(limit)
            break
        except OverflowError:
            limit = int(limit / 10)


def select_rows_for_testing(rows, limit):
    if len(rows) <= limit:
        return rows

    labeled_rows = {"0": [], "1": []}
    other_rows = []
    for row in rows:
        label = (row.get("label") or "").strip()
        if label in labeled_rows:
            labeled_rows[label].append(row)
        else:
            other_rows.append(row)

    if labeled_rows["0"] and labeled_rows["1"]:
        randomizer = random.Random(42)
        selected = []
        for label in ["0", "1"]:
            label_rows = labeled_rows[label][:]
            randomizer.shuffle(label_rows)
            quota = round(limit * (len(label_rows) / len(rows)))
            selected.extend(label_rows[:quota])

        remaining_pool = [
            row
            for label in ["0", "1"]
            for row in labeled_rows[label]
            if row not in selected
        ]
        randomizer.shuffle(remaining_pool)
        selected.extend(remaining_pool[: max(0, limit - len(selected))])
        randomizer.shuffle(selected)
        return selected[:limit]

    return rows[:limit]


def get_predictor():
    predictor = current_app.extensions.get("email_predictor")
    if predictor is None:
        predictor = EmailPredictor(
            current_app.config["MODEL_PATH"],
            current_app.config["TOKENIZER_PATH"],
            current_app.config["MODEL_CONFIG_PATH"],
        )
        current_app.extensions["email_predictor"] = predictor
    return predictor


@main_bp.route("/")
def index():
    return redirect(url_for("main.dashboard"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    latest = DatasetEvaluation.query.order_by(DatasetEvaluation.created_at.desc()).first()

    return render_template(
        "dashboard.html",
        result=evaluation_to_dict(latest) if latest else None,
    )


@main_bp.route("/detect", methods=["GET", "POST"])
@login_required
def detect():
    return redirect(url_for("main.dataset_test"))


@main_bp.route("/result/<int:detection_id>")
@login_required
def result(detection_id):
    detection = Detection.query.get_or_404(detection_id)
    return render_template("result.html", detection=detection)


@main_bp.route("/latest-result")
@login_required
def latest_result():
    return redirect(url_for("main.dataset_result"))


@main_bp.route("/history")
@login_required
def history():
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", "created_at")
    direction = request.args.get("direction", "desc")

    sort_columns = {
        "created_at": DatasetEvaluation.created_at,
        "filename": DatasetEvaluation.filename,
        "tested_total": DatasetEvaluation.tested_total,
        "accuracy": DatasetEvaluation.accuracy,
        "f1": DatasetEvaluation.f1,
    }
    sort_column = sort_columns.get(sort, DatasetEvaluation.created_at)
    order_by = sort_column.asc() if direction == "asc" else sort_column.desc()

    query = DatasetEvaluation.query
    if q:
        search = f"%{q}%"
        query = query.filter(
            or_(
                DatasetEvaluation.filename.like(search),
                DatasetEvaluation.id.cast(db.String).like(search),
            )
        )

    pagination = (
        query.order_by(order_by)
        .paginate(page=page, per_page=10, error_out=False)
    )
    return render_template(
        "history.html",
        pagination=pagination,
        q=q,
        sort=sort,
        direction=direction,
    )


@main_bp.route("/dataset-evaluations/<int:evaluation_id>/edit", methods=["POST"])
@login_required
def edit_dataset_evaluation(evaluation_id):
    evaluation = DatasetEvaluation.query.get_or_404(evaluation_id)
    filename = request.form.get("filename", "").strip()

    if not filename:
        flash("Nama dataset tidak boleh kosong.", "warning")
        return redirect(url_for("main.history"))

    evaluation.filename = filename[:255]
    db.session.commit()
    flash("Data riwayat berhasil diperbarui.", "success")
    return redirect(url_for("main.history"))


@main_bp.route("/dataset-evaluations/<int:evaluation_id>/delete", methods=["POST"])
@login_required
def delete_dataset_evaluation(evaluation_id):
    evaluation = DatasetEvaluation.query.get_or_404(evaluation_id)
    db.session.delete(evaluation)
    db.session.commit()
    flash("Data riwayat berhasil dihapus.", "success")
    return redirect(url_for("main.history"))


@main_bp.route("/dataset-test", methods=["GET", "POST"])
@login_required
def dataset_test():
    form = DatasetTestForm()
    result = None

    if form.validate_on_submit():
        file_storage = form.dataset.data
        limit = form.limit.data or 500

        try:
            allow_large_csv_fields()
            raw_content = file_storage.stream.read().decode("utf-8-sig")
            stream = io.StringIO(raw_content)
            reader = csv.DictReader(stream)
            if not reader.fieldnames or "text_combined" not in reader.fieldnames:
                flash("Dataset harus memiliki kolom text_combined.", "danger")
                return render_template("dataset_test.html", form=form, result=result)

            all_rows = list(reader)
            initial_total = len(all_rows)
            blank_text = sum(
                1 for row in all_rows if not (row.get("text_combined") or "").strip()
            )
            duplicate_count = max(
                0,
                initial_total
                - len(
                    {
                        (
                            (row.get("text_combined") or "").strip(),
                            (row.get("label") or "").strip(),
                        )
                        for row in all_rows
                    }
                ),
            )

            cleaned_rows = []
            seen = set()
            cleaned_label_counts = {"0": 0, "1": 0}
            for row in all_rows:
                text = (row.get("text_combined") or "").strip()
                if not text:
                    continue
                label = (row.get("label") or "").strip()
                key = (text, label)
                if key in seen:
                    continue
                seen.add(key)
                if label in cleaned_label_counts:
                    cleaned_label_counts[label] += 1
                cleaned_rows.append(row)

            rows = select_rows_for_testing(cleaned_rows, limit)
            texts = [(row.get("text_combined") or "").strip() for row in rows]
            label_counts = {"0": 0, "1": 0}
            for row in rows:
                label = (row.get("label") or "").strip()
                if label in label_counts:
                    label_counts[label] += 1

            if not texts:
                flash("Tidak ada teks valid pada dataset.", "warning")
                return render_template("dataset_test.html", form=form, result=result)

            predictions = get_predictor().predict_texts(texts)
        except UnicodeDecodeError:
            flash("File CSV harus memakai encoding UTF-8.", "danger")
            return render_template("dataset_test.html", form=form, result=result)
        except csv.Error as exc:
            flash(f"File CSV tidak dapat dibaca: {exc}", "danger")
            return render_template("dataset_test.html", form=form, result=result)
        except ModelArtifactsMissing as exc:
            flash(str(exc), "danger")
            return render_template("dataset_test.html", form=form, result=result)

        total = len(predictions)
        cleaned_total = len(cleaned_rows)
        legitimate = sum(1 for item in predictions if item["label"] == 0)
        phishing = sum(1 for item in predictions if item["label"] == 1)

        has_label = "label" in (reader.fieldnames or [])
        tn = fp = fn = tp = 0
        evaluated = 0
        for row, prediction in zip(rows, predictions):
            raw_label = (row.get("label") or "").strip()
            if raw_label in {"0", "1"}:
                evaluated += 1
                actual = int(raw_label)
                predicted = prediction["label"]
                if actual == 0 and predicted == 0:
                    tn += 1
                elif actual == 0 and predicted == 1:
                    fp += 1
                elif actual == 1 and predicted == 0:
                    fn += 1
                elif actual == 1 and predicted == 1:
                    tp += 1

        correct = tn + tp
        accuracy = (correct / evaluated * 100) if evaluated else None
        precision = (tp / (tp + fp) * 100) if (tp + fp) else None
        recall = (tp / (tp + fn) * 100) if (tp + fn) else None
        f1 = (
            (2 * precision * recall / (precision + recall))
            if precision is not None and recall is not None and (precision + recall)
            else None
        )
        samples = []
        for row, prediction in zip(rows, predictions):
            samples.append(
                {
                    "text": row.get("text_combined") or "",
                    "actual": (row.get("label") or "-") if has_label else "-",
                    "predicted": prediction["predicted_name"],
                    "probability": prediction["probability"],
                }
            )

        result = {
            "filename": file_storage.filename,
            "initial_total": initial_total,
            "blank_text": blank_text,
            "duplicate_count": duplicate_count,
            "after_cleaning": cleaned_total,
            "tested_total": total,
            "cleaned_label_counts": cleaned_label_counts,
            "label_counts": label_counts,
            "total": total,
            "legitimate": legitimate,
            "phishing": phishing,
            "evaluated": evaluated,
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "confusion_matrix": {
                "tn": tn,
                "fp": fp,
                "fn": fn,
                "tp": tp,
            },
            "samples": samples,
        }
        evaluation = DatasetEvaluation(
            admin_id=current_user.id,
            filename=file_storage.filename,
            initial_total=initial_total,
            blank_text=blank_text,
            duplicate_count=duplicate_count,
            after_cleaning=cleaned_total,
            tested_total=total,
            legitimate=legitimate,
            phishing=phishing,
            evaluated=evaluated,
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1=f1,
            confusion_matrix=result["confusion_matrix"],
            label_counts=label_counts,
            cleaned_label_counts=cleaned_label_counts,
            samples=samples,
        )
        db.session.add(evaluation)
        db.session.commit()
        result["id"] = evaluation.id
        session.pop("dataset_result", None)
        session["last_dataset_evaluation_id"] = evaluation.id
        session.modified = True
        flash("Dataset berhasil diuji.", "success")
        return redirect(url_for("main.dataset_result", id=evaluation.id))

    return render_template("dataset_test.html", form=form, result=result)


@main_bp.route("/dataset-result")
@login_required
def dataset_result():
    evaluation_id = request.args.get("id", type=int)
    if evaluation_id:
        evaluation = DatasetEvaluation.query.get_or_404(evaluation_id)
    else:
        evaluation = DatasetEvaluation.query.order_by(DatasetEvaluation.created_at.desc()).first()

    if not evaluation:
        flash("Belum ada hasil pengujian dataset. Silakan upload dataset terlebih dahulu.", "info")
        return redirect(url_for("main.dataset_test"))

    evaluations = get_evaluation_options()
    return render_template(
        "dataset_result.html",
        result=evaluation_to_dict(evaluation),
        evaluations=evaluations,
    )


@main_bp.route("/dataset-report")
@login_required
def dataset_report():
    evaluation_id = request.args.get("id", type=int)
    if evaluation_id:
        evaluation = DatasetEvaluation.query.get_or_404(evaluation_id)
    else:
        evaluation = DatasetEvaluation.query.order_by(DatasetEvaluation.created_at.desc()).first()

    if not evaluation:
        flash("Belum ada laporan pengujian dataset. Silakan upload dataset terlebih dahulu.", "info")
        return redirect(url_for("main.dataset_test"))

    evaluations = get_evaluation_options()
    return render_template(
        "dataset_report.html",
        result=evaluation_to_dict(evaluation),
        evaluations=evaluations,
    )


@main_bp.route("/report")
@login_required
def report():
    return redirect(url_for("main.dataset_report"))


@main_bp.route("/report/export.csv")
@login_required
def export_report_csv():
    evaluation_id = request.args.get("id", type=int)
    if evaluation_id:
        evaluation = DatasetEvaluation.query.get_or_404(evaluation_id)
    else:
        evaluation = DatasetEvaluation.query.order_by(DatasetEvaluation.created_at.desc()).first()
    if not evaluation:
        flash("Belum ada hasil pengujian dataset untuk diexport.", "info")
        return redirect(url_for("main.dataset_test"))

    result = evaluation_to_dict(evaluation)
    lines = ["text,actual_label,predicted_name,probability"]
    for row in result.get("samples", []):
        text = row["text"].replace('"', '""')
        lines.append(
            f'"{text}",{row["actual"]},{row["predicted"]},{row["probability"]:.6f}'
        )

    return Response(
        "\n".join(lines),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=laporan_pengujian.csv"},
    )


def get_evaluation_options():
    return (
        DatasetEvaluation.query.order_by(DatasetEvaluation.created_at.desc())
        .with_entities(
            DatasetEvaluation.id,
            DatasetEvaluation.filename,
            DatasetEvaluation.created_at,
        )
        .all()
    )


def evaluation_to_dict(evaluation):
    return {
        "id": evaluation.id,
        "filename": evaluation.filename,
        "initial_total": evaluation.initial_total,
        "blank_text": evaluation.blank_text,
        "duplicate_count": evaluation.duplicate_count,
        "after_cleaning": evaluation.after_cleaning,
        "tested_total": evaluation.tested_total or evaluation.after_cleaning,
        "total": evaluation.tested_total or evaluation.after_cleaning,
        "legitimate": evaluation.legitimate,
        "phishing": evaluation.phishing,
        "evaluated": evaluation.evaluated,
        "accuracy": evaluation.accuracy,
        "precision": evaluation.precision,
        "recall": evaluation.recall,
        "f1": evaluation.f1,
        "confusion_matrix": evaluation.confusion_matrix,
        "label_counts": evaluation.label_counts,
        "cleaned_label_counts": evaluation.cleaned_label_counts or evaluation.label_counts,
        "samples": evaluation.samples,
        "created_at": evaluation.created_at,
    }
