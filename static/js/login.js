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
    const canvas = document.getElementById("loginNetwork");
    if (!canvas) {
        return;
    }

    const ctx = canvas.getContext("2d");
    const points = [];
    const pointer = { x: 0, y: 0, active: false };

    function resize() {
        canvas.width = window.innerWidth * window.devicePixelRatio;
        canvas.height = window.innerHeight * window.devicePixelRatio;
        canvas.style.width = window.innerWidth + "px";
        canvas.style.height = window.innerHeight + "px";
        ctx.setTransform(window.devicePixelRatio, 0, 0, window.devicePixelRatio, 0, 0);

        points.length = 0;
        const density = window.innerWidth <= 576 ? 26000 : 18000;
        const minimum = window.innerWidth <= 576 ? 24 : 34;
        const count = Math.max(minimum, Math.floor((window.innerWidth * window.innerHeight) / density));
        for (let i = 0; i < count; i += 1) {
            points.push({
                x: Math.random() * window.innerWidth,
                y: Math.random() * window.innerHeight,
                vx: (Math.random() - 0.5) * 0.55,
                vy: (Math.random() - 0.5) * 0.55,
            });
        }
    }

    function drawLine(a, b, opacity) {
        ctx.strokeStyle = "rgba(255, 226, 37, " + opacity + ")";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
    }

    function tick() {
        ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);

        for (const point of points) {
            point.x += point.vx;
            point.y += point.vy;

            if (point.x < -20 || point.x > window.innerWidth + 20) {
                point.vx *= -1;
            }
            if (point.y < -20 || point.y > window.innerHeight + 20) {
                point.vy *= -1;
            }

            ctx.fillStyle = "rgba(255, 226, 37, 0.88)";
            ctx.shadowColor = "rgba(255, 226, 37, 0.7)";
            ctx.shadowBlur = 10;
            ctx.beginPath();
            ctx.arc(point.x, point.y, 2.2, 0, Math.PI * 2);
            ctx.fill();
            ctx.shadowBlur = 0;
        }

        for (let i = 0; i < points.length; i += 1) {
            for (let j = i + 1; j < points.length; j += 1) {
                const dx = points[i].x - points[j].x;
                const dy = points[i].y - points[j].y;
                const distance = Math.sqrt(dx * dx + dy * dy);
                if (distance < 135) {
                    drawLine(points[i], points[j], (1 - distance / 135) * 0.45);
                }
            }

            if (pointer.active) {
                const dx = points[i].x - pointer.x;
                const dy = points[i].y - pointer.y;
                const distance = Math.sqrt(dx * dx + dy * dy);
                if (distance < 165) {
                    drawLine(points[i], pointer, (1 - distance / 165) * 0.75);
                }
            }
        }

        requestAnimationFrame(tick);
    }

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", function (event) {
        pointer.x = event.clientX;
        pointer.y = event.clientY;
        pointer.active = true;
    });
    window.addEventListener("pointerleave", function () {
        pointer.active = false;
    });

    resize();
    tick();
}());
