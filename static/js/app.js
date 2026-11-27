(function () {
    const iconBoth = '<svg viewBox="0 0 24 24"><path d="m8 9 4-4 4 4"/><path d="m8 15 4 4 4-4"/></svg>';
    const iconAsc = '<svg viewBox="0 0 24 24"><path d="m7 14 5-5 5 5"/></svg>';
    const iconDesc = '<svg viewBox="0 0 24 24"><path d="m7 10 5 5 5-5"/></svg>';

    function normalizeValue(value) {
        const text = value.trim().toLowerCase();
        const numeric = text.replace(/[%.,]/g, function (match) {
            return match === "," ? "." : "";
        });
        const number = Number(numeric.replace(/[^\d.-]/g, ""));

        if (text && !Number.isNaN(number) && /\d/.test(text)) {
            return number;
        }

        const date = Date.parse(text);
        if (!Number.isNaN(date) && /\d{4}-\d{2}-\d{2}/.test(text)) {
            return date;
        }

        return text;
    }

    document.querySelectorAll("table.sortable-table").forEach(function (table) {
        const headers = table.querySelectorAll("thead th");
        const tbody = table.querySelector("tbody");

        if (!tbody) {
            return;
        }

        headers.forEach(function (header, index) {
            if (header.classList.contains("no-sort")) {
                return;
            }

            const label = header.textContent.trim();
            header.textContent = "";

            const button = document.createElement("button");
            const text = document.createElement("span");
            const icon = document.createElement("span");

            button.type = "button";
            button.className = "client-sort-button";
            button.setAttribute("aria-label", "Urutkan " + label);
            button.dataset.direction = "none";

            text.textContent = label;
            icon.className = "client-sort-icon";
            icon.innerHTML = iconBoth;

            button.appendChild(text);
            button.appendChild(icon);
            header.appendChild(button);

            button.addEventListener("click", function () {
                const nextDirection = button.dataset.direction === "asc" ? "desc" : "asc";
                const rows = Array.from(tbody.querySelectorAll("tr"));

                headers.forEach(function (otherHeader) {
                    const otherButton = otherHeader.querySelector(".client-sort-button");
                    const otherIcon = otherHeader.querySelector(".client-sort-icon");
                    if (otherButton && otherButton !== button) {
                        otherButton.dataset.direction = "none";
                        otherButton.classList.remove("is-active");
                    }
                    if (otherIcon && otherButton !== button) {
                        otherIcon.innerHTML = iconBoth;
                    }
                });

                rows.sort(function (leftRow, rightRow) {
                    const left = normalizeValue((leftRow.children[index] || {}).textContent || "");
                    const right = normalizeValue((rightRow.children[index] || {}).textContent || "");
                    const result = typeof left === "number" && typeof right === "number"
                        ? left - right
                        : String(left).localeCompare(String(right), "id", { numeric: true });

                    return nextDirection === "asc" ? result : -result;
                });

                rows.forEach(function (row) {
                    tbody.appendChild(row);
                });

                button.dataset.direction = nextDirection;
                button.classList.add("is-active");
                icon.innerHTML = nextDirection === "asc" ? iconAsc : iconDesc;
                table.dispatchEvent(new CustomEvent("table:sorted"));
            });
        });
    });
}());

(function () {
    document.querySelectorAll("table.paginated-table").forEach(function (table) {
        const tbody = table.querySelector("tbody");
        const tableId = table.id;
        const pagination = document.querySelector('[data-pagination-for="' + tableId + '"]');
        const pageSizeControl = document.querySelector('[data-page-size-control="' + tableId + '"]');

        if (!tbody || !pagination || !pageSizeControl) {
            return;
        }

        const info = pagination.querySelector(".pagination-info");
        const pageText = pagination.querySelector(".pagination-page");
        const prevButton = pagination.querySelector('[data-page-action="prev"]');
        const nextButton = pagination.querySelector('[data-page-action="next"]');
        let currentPage = 1;

        function rows() {
            return Array.from(tbody.querySelectorAll("tr"));
        }

        function pageSize() {
            const value = pageSizeControl.value;
            if (value === "all") {
                return rows().length || 1;
            }
            return Number(value) || Number(table.dataset.defaultPageSize) || 5;
        }

        function render() {
            const allRows = rows();
            const totalRows = allRows.length;
            const size = pageSize();
            const totalPages = Math.max(1, Math.ceil(totalRows / size));

            currentPage = Math.min(Math.max(currentPage, 1), totalPages);

            const start = (currentPage - 1) * size;
            const end = pageSizeControl.value === "all" ? totalRows : start + size;

            allRows.forEach(function (row, index) {
                row.hidden = index < start || index >= end;
            });

            const from = totalRows ? start + 1 : 0;
            const to = Math.min(end, totalRows);

            if (info) {
                info.textContent = "Menampilkan " + from + "-" + to + " dari " + totalRows + " data";
            }
            if (pageText) {
                pageText.textContent = currentPage + " / " + totalPages;
            }
            if (prevButton) {
                prevButton.disabled = currentPage <= 1;
            }
            if (nextButton) {
                nextButton.disabled = currentPage >= totalPages;
            }
        }

        pageSizeControl.addEventListener("change", function () {
            currentPage = 1;
            render();
        });

        if (prevButton) {
            prevButton.addEventListener("click", function () {
                currentPage -= 1;
                render();
            });
        }

        if (nextButton) {
            nextButton.addEventListener("click", function () {
                currentPage += 1;
                render();
            });
        }

        table.addEventListener("table:sorted", function () {
            currentPage = 1;
            render();
        });

        render();
    });
}());

(function () {
    window.requestAnimationFrame(function () {
        document.documentElement.classList.add("page-ready");
    });

    window.addEventListener("pageshow", function () {
        document.documentElement.classList.remove("page-leaving");
        document.documentElement.classList.add("page-ready");
    });

    document.addEventListener("click", function (event) {
        const link = event.target.closest("a[href]");
        if (!link) {
            return;
        }

        const href = link.getAttribute("href");
        const url = new URL(link.href, window.location.href);
        const isInternal = url.origin === window.location.origin;
        const isSamePage =
            url.pathname === window.location.pathname &&
            url.search === window.location.search &&
            !url.hash;
        const opensElsewhere = link.target && link.target !== "_self";
        const isModifiedClick = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
        const skipsTransition =
            href.startsWith("#") ||
            link.hasAttribute("download") ||
            link.dataset.bsToggle ||
            url.pathname.endsWith(".csv") ||
            url.pathname.includes("/report/export.csv");

        if (!isInternal || isSamePage || opensElsewhere || isModifiedClick || skipsTransition) {
            return;
        }

        event.preventDefault();
        document.documentElement.classList.add("page-leaving");
        window.setTimeout(function () {
            window.location.href = link.href;
        }, 170);
    });
}());

(function () {
    document.querySelectorAll(".auto-dismiss-alert").forEach(function (alertElement) {
        const delay = Number(alertElement.getAttribute("data-dismiss-after")) || 8000;
        window.setTimeout(function () {
            if (!alertElement.isConnected) {
                return;
            }

            const alertInstance = bootstrap.Alert.getOrCreateInstance(alertElement);
            alertElement.classList.add("alert-leaving");
            window.setTimeout(function () {
                alertInstance.close();
            }, 180);
        }, delay);
    });
}());

(function () {
    const layout = document.getElementById("appLayout");
    const sidebar = document.getElementById("appSidebar");
    const sidebarToggle = document.getElementById("sidebarToggle");
    const mobileMenuButton = document.getElementById("mobileMenuButton");
    const mobileOverlay = document.getElementById("mobileOverlay");
    const storageKey = "projectAzmiSidebarCollapsed";

    if (layout && window.localStorage.getItem(storageKey) === "true") {
        layout.classList.add("sidebar-collapsed");
    }

    function closeMobileMenu() {
        document.body.classList.remove("mobile-menu-open");
    }

    if (sidebarToggle && layout) {
        sidebarToggle.addEventListener("click", function () {
            if (window.matchMedia("(max-width: 768px)").matches) {
                closeMobileMenu();
                return;
            }
            layout.classList.toggle("sidebar-collapsed");
            document.documentElement.classList.toggle(
                "sidebar-prefers-collapsed",
                layout.classList.contains("sidebar-collapsed")
            );
            window.localStorage.setItem(
                storageKey,
                String(layout.classList.contains("sidebar-collapsed"))
            );
        });
    }

    if (mobileMenuButton) {
        mobileMenuButton.addEventListener("click", function () {
            document.body.classList.add("mobile-menu-open");
        });
    }

    if (mobileOverlay) {
        mobileOverlay.addEventListener("click", closeMobileMenu);
    }

    if (sidebar) {
        sidebar.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", closeMobileMenu);
        });
    }

    window.addEventListener("resize", function () {
        if (!window.matchMedia("(max-width: 768px)").matches) {
            closeMobileMenu();
        }
    });
}());

(function () {
    const editModal = document.getElementById("editEvaluationModal");
    const editForm = document.getElementById("editEvaluationForm");
    const editFilename = document.getElementById("editFilename");

    if (editModal && editForm && editFilename) {
        editModal.addEventListener("show.bs.modal", function (event) {
            const button = event.relatedTarget;
            editForm.action = button.getAttribute("data-edit-url");
            editFilename.value = button.getAttribute("data-filename") || "";
            setTimeout(function () {
                editFilename.focus();
                editFilename.select();
            }, 160);
        });
    }

    const deleteModal = document.getElementById("deleteEvaluationModal");
    const deleteForm = document.getElementById("deleteEvaluationForm");
    const deleteFilename = document.getElementById("deleteFilename");

    if (deleteModal && deleteForm && deleteFilename) {
        deleteModal.addEventListener("show.bs.modal", function (event) {
            const button = event.relatedTarget;
            deleteForm.action = button.getAttribute("data-delete-url");
            deleteFilename.textContent = button.getAttribute("data-filename") || "dataset";
        });
    }

    const sampleTextModal = document.getElementById("sampleTextModal");
    const sampleTextTitle = document.getElementById("sampleTextTitle");
    const sampleActual = document.getElementById("sampleActual");
    const samplePredicted = document.getElementById("samplePredicted");
    const sampleProbability = document.getElementById("sampleProbability");
    const sampleFullText = document.getElementById("sampleFullText");
    const sampleReasonSummary = document.getElementById("sampleReasonSummary");
    const sampleReasonList = document.getElementById("sampleReasonList");

    function parsePercent(value) {
        const number = Number(String(value || "").replace("%", ""));
        return Number.isNaN(number) ? 0 : number;
    }

    function findPredictionReasons(text, predicted, probability) {
        const lowerText = String(text || "").toLowerCase();
        const reasons = [];
        const patterns = [
            {
                label: "Mengandung tautan atau alamat web yang sering muncul pada email phishing.",
                regex: /\b(http|https|www|website|\.com|\.net|\.org)\b/,
            },
            {
                label: "Ada kata bernuansa promosi/penawaran yang agresif.",
                regex: /\b(free|winner|win|prize|bonus|discount|cheap|lowest|offer|deal|sale|save|limited)\b/,
            },
            {
                label: "Ada ajakan tindakan yang umum pada email mencurigakan.",
                regex: /\b(click|verify|confirm|login|sign in|update|register|download|open|attached|attachment)\b/,
            },
            {
                label: "Ada konteks akun, password, atau pembayaran yang perlu diwaspadai.",
                regex: /\b(account|password|bank|payment|invoice|credit|card|transfer|claim|security)\b/,
            },
            {
                label: "Teks berisi pola kontak/alamat yang tidak rapi atau bercampur angka.",
                regex: /\b\d{4,}\b|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}/,
            },
            {
                label: "Teks menyerupai pesan massal atau marketing, bukan percakapan email normal.",
                regex: /\b(mail|mailing list|subscribe|unsubscribe|software|business|representative|industry)\b/,
            },
        ];

        patterns.forEach(function (item) {
            if (item.regex.test(lowerText)) {
                reasons.push(item.label);
            }
        });

        if (predicted === "Spam/Phishing") {
            if (probability >= 90) {
                reasons.unshift("Model memberi probability sangat tinggi untuk kelas Spam/Phishing.");
            } else if (probability >= 60) {
                reasons.unshift("Model memberi probability cukup kuat untuk kelas Spam/Phishing.");
            } else {
                reasons.unshift("Model memilih kelas Spam/Phishing, tetapi confidence tidak terlalu tinggi.");
            }
        } else if (probability <= 10) {
            reasons.unshift("Probability Spam/Phishing sangat rendah, sehingga model menilai email lebih aman.");
        } else {
            reasons.unshift("Model menilai pola teks lebih dekat ke kelas Legitimate.");
        }

        return reasons.slice(0, 5);
    }

    if (
        sampleTextModal &&
        sampleTextTitle &&
        sampleActual &&
        samplePredicted &&
        sampleProbability &&
        sampleFullText &&
        sampleReasonSummary &&
        sampleReasonList
    ) {
        sampleTextModal.addEventListener("show.bs.modal", function (event) {
            const button = event.relatedTarget;
            const predicted = button.getAttribute("data-sample-predicted") || "-";
            const probability = button.getAttribute("data-sample-probability") || "-";
            const text = button.getAttribute("data-sample-text") || "-";
            const reasons = findPredictionReasons(text, predicted, parsePercent(probability));

            sampleTextTitle.textContent = "Sampel #" + (button.getAttribute("data-sample-number") || "-");
            sampleActual.textContent = button.getAttribute("data-sample-actual") || "-";
            samplePredicted.textContent = predicted;
            sampleProbability.textContent = probability;
            sampleFullText.textContent = text;
            sampleReasonSummary.textContent = predicted === "Spam/Phishing"
                ? "Email ini diprediksi phishing/spam karena model melihat pola teks berikut."
                : "Email ini diprediksi legitimate karena indikasi phishing/spam pada teks relatif rendah.";
            sampleReasonList.textContent = "";
            reasons.forEach(function (reason) {
                const item = document.createElement("li");
                item.textContent = reason;
                sampleReasonList.appendChild(item);
            });
        });
    }
}());

(function () {
    const canvas = document.getElementById("appNetwork");
    if (!canvas) {
        return;
    }

    const ctx = canvas.getContext("2d");
    const points = [];

    function resize() {
        const width = window.innerWidth;
        const height = window.innerHeight;
        canvas.width = width * window.devicePixelRatio;
        canvas.height = height * window.devicePixelRatio;
        canvas.style.width = width + "px";
        canvas.style.height = height + "px";
        ctx.setTransform(window.devicePixelRatio, 0, 0, window.devicePixelRatio, 0, 0);

        points.length = 0;
        const density = width <= 576 ? 30000 : 23000;
        const count = Math.max(width <= 576 ? 20 : 34, Math.floor((width * height) / density));
        for (let i = 0; i < count; i += 1) {
            points.push({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.35,
                vy: (Math.random() - 0.5) * 0.35,
            });
        }
    }

    function tick() {
        const width = window.innerWidth;
        const height = window.innerHeight;
        ctx.clearRect(0, 0, width, height);

        for (const point of points) {
            point.x += point.vx;
            point.y += point.vy;
            if (point.x < -16 || point.x > width + 16) point.vx *= -1;
            if (point.y < -16 || point.y > height + 16) point.vy *= -1;

            ctx.fillStyle = "rgba(255, 226, 37, 0.54)";
            ctx.beginPath();
            ctx.arc(point.x, point.y, 1.8, 0, Math.PI * 2);
            ctx.fill();
        }

        for (let i = 0; i < points.length; i += 1) {
            for (let j = i + 1; j < points.length; j += 1) {
                const dx = points[i].x - points[j].x;
                const dy = points[i].y - points[j].y;
                const distance = Math.sqrt(dx * dx + dy * dy);
                if (distance < 120) {
                    ctx.strokeStyle = "rgba(255, 226, 37, " + ((1 - distance / 120) * 0.26) + ")";
                    ctx.lineWidth = 1;
                    ctx.beginPath();
                    ctx.moveTo(points[i].x, points[i].y);
                    ctx.lineTo(points[j].x, points[j].y);
                    ctx.stroke();
                }
            }
        }

        requestAnimationFrame(tick);
    }

    window.addEventListener("resize", resize);
    resize();
    tick();
}());
