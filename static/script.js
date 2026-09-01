document.addEventListener("DOMContentLoaded", () => {

    // Toast Notifications
    document.querySelectorAll(".toast").forEach((toast) => {
        bootstrap.Toast.getOrCreateInstance(toast, {
            delay: 4500
        }).show();
    });


    // Toggle Password Visibility
    document.querySelectorAll(".toggle-password").forEach((button) => {

        button.addEventListener("click", () => {

            const input = button.closest(".input-group")
                .querySelector(".password-input");

            const icon = button.querySelector("i");

            input.type =
                input.type === "password"
                ? "text"
                : "password";

            icon.classList.toggle("fa-eye");
            icon.classList.toggle("fa-eye-slash");

        });

    });


    // Password Strength Checker
    document.querySelectorAll(".password-rules-form").forEach((form) => {

        const password = form.querySelector(".strength-password");
        const confirm = form.querySelector(".confirm-password");
        const progress = form.querySelector(".progress-bar");

        const rules = {

            length: (value) => value.length >= 8,
            upper: (value) => /[A-Z]/.test(value),
            lower: (value) => /[a-z]/.test(value),
            number: (value) => /\d/.test(value),
            special: (value) => /[^A-Za-z0-9]/.test(value),
            match: (value) =>
                value.length > 0 &&
                value === confirm.value

        };


        const update = () => {

            const value = password.value;

            let score = 0;

            Object.entries(rules).forEach(([name, test]) => {

                const item = form.querySelector(
                    `[data-rule="${name}"]`
                );

                const valid = test(value);

                if (valid) score++;

                item.classList.toggle("valid", valid);

                item.querySelector("i").className =
                    valid
                        ? "fa-solid fa-circle-check"
                        : "fa-regular fa-circle";

            });


            const percent = Math.round(
                (score / Object.keys(rules).length) * 100
            );

            progress.style.width = `${percent}%`;

            progress.className =
                `progress-bar ${
                    percent < 50
                    ? "bg-danger"
                    : percent < 84
                    ? "bg-warning"
                    : "bg-success"
                }`;

        };


        password.addEventListener("input", update);
        confirm.addEventListener("input", update);

        update();

    });



    // ===========================
    // CHART.JS SECTION
    // ===========================

    if (window.healthCharts && window.Chart) {

        const darkMode =
            document.body.classList.contains("dark-mode");


        const textColor =
            darkMode
            ? "#ffffff"
            : "#172033";


        const gridColor =
            darkMode
            ? "rgba(255,255,255,0.15)"
            : "rgba(0,0,0,0.08)";


        const chartColors = [

            "#0b5cab",
            "#16a3b8",
            "#168a55",
            "#f59e0b",
            "#ef4444",
            "#64748b",
            "#8b5cf6",
            "#06b6d4",
            "#14b8a6",
            "#f43f5e"

        ];


        const makeChart = (id, type, title, payload) => {

            const canvas =
                document.getElementById(id);


            if (!canvas || !payload)
                return;


            new Chart(canvas, {

                type: type,

                data: {

                    labels: payload.labels,

                    datasets: [{

                        label: title,

                        data: payload.values,

                        backgroundColor:

                            type === "line"
                            ? "rgba(11,92,171,0.20)"
                            : chartColors,


                        borderColor:

                            type === "line"
                            ? "#0b5cab"
                            : chartColors,


                        borderWidth: 2,

                        fill: type === "line",

                        tension:
                            type === "line"
                            ? 0.3
                            : 0

                    }]

                },


                options: {

                    responsive: true,

                    maintainAspectRatio: false,


                    plugins: {

                        legend: {

                            display:
                                type !== "bar" &&
                                type !== "line",

                            labels: {

                                color: textColor

                            }

                        },


                        title: {

                            display: true,

                            text: title,

                            color: textColor,

                            font: {

                                size: 16

                            }

                        }

                    },


                    scales:

                        (type === "bar" ||
                         type === "line")

                        ? {

                            x: {

                                ticks: {

                                    color: textColor

                                },

                                grid: {

                                    color: gridColor

                                }

                            },


                            y: {

                                beginAtZero: true,

                                ticks: {

                                    color: textColor

                                },

                                grid: {

                                    color: gridColor

                                }

                            }

                        }

                        : {}

                }

            });

        };


        // Create Charts

        makeChart(
            "bmiChart",
            "doughnut",
            "BMI Distribution",
            window.healthCharts.bmi
        );

        makeChart(
            "ageChart",
            "bar",
            "Age Distribution",
            window.healthCharts.age
        );

        makeChart(
            "stressChart",
            "doughnut",
            "Stress Level",
            window.healthCharts.stress
        );

        makeChart(
            "sleepChart",
            "bar",
            "Sleep Analysis",
            window.healthCharts.sleep
        );

        makeChart(
            "exerciseChart",
            "pie",
            "Exercise Frequency",
            window.healthCharts.exercise
        );

        makeChart(
            "attendanceChart",
            "line",
            "Attendance",
            window.healthCharts.attendance
        );

    }

});



// =========================
// DARK MODE TOGGLE
// =========================

const toggleButton =
    document.getElementById("theme-toggle");


if (toggleButton) {

    const icon =
        toggleButton.querySelector("i");


    // Load saved theme

    if (localStorage.getItem("theme") === "dark") {

        document.body.classList.add("dark-mode");

        icon.classList.replace(
            "fa-moon",
            "fa-sun"
        );

    }


    // Toggle theme

    toggleButton.addEventListener("click", () => {

        document.body.classList.toggle("dark-mode");


        if (
            document.body.classList.contains("dark-mode")
        ) {

            localStorage.setItem(
                "theme",
                "dark"
            );

            icon.classList.replace(
                "fa-moon",
                "fa-sun"
            );

        }

        else {

            localStorage.setItem(
                "theme",
                "light"
            );

            icon.classList.replace(
                "fa-sun",
                "fa-moon"
            );

        }


        // Refresh page to update charts

        location.reload();

    });

}

/* ================= PROFILE EDIT ================= */

const editProfileBtn =
    document.getElementById("editProfileBtn");

const saveProfileBtn =
    document.getElementById("saveProfileBtn");

const cancelProfileBtn =
    document.getElementById("cancelProfileBtn");

const profileFields =
    document.querySelectorAll(".profile-field");

let originalProfileValues = {};


if (editProfileBtn) {

    editProfileBtn.addEventListener("click", function () {

        profileFields.forEach(function(field) {

            originalProfileValues[field.name] =
                field.value;

            field.disabled = false;

        });

        editProfileBtn.classList.add("d-none");

        saveProfileBtn.classList.remove("d-none");

        cancelProfileBtn.classList.remove("d-none");

    });


    cancelProfileBtn.addEventListener("click", function () {

        profileFields.forEach(function(field) {

            field.value =
                originalProfileValues[field.name];

            field.disabled = true;

        });

        editProfileBtn.classList.remove("d-none");

        saveProfileBtn.classList.add("d-none");

        cancelProfileBtn.classList.add("d-none");

    });

}