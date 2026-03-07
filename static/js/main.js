/* Глобальные улучшения UX: таймер до следующего запуска и общие утилиты страницы. */
(function () {
    "use strict";

    /**
     * Инициализирует таймер обратного отсчета до ближайшего автоматического запуска.
     * @returns {void}
     */
    function initNextRunCountdown() {
        // Получаем DOM-элемент даты следующего запуска из шапки.
        const dateNode = document.querySelector(".next-run-date[data-next-run]");
        // Получаем DOM-элемент для текста обратного отсчета.
        const countdownNode = document.getElementById("next-run-countdown");
        if (!dateNode || !countdownNode) {
            return;
        }

        // Парсим ISO дату целевого времени следующего запуска.
        const targetDate = new Date(dateNode.dataset.nextRun);
        if (Number.isNaN(targetDate.getTime())) {
            countdownNode.textContent = "Некорректная дата запуска";
            return;
        }

        /**
         * Обновляет текст обратного отсчета на основе текущего времени.
         * @returns {void}
         */
        function updateCountdown() {
            // Вычисляем остаток времени в секундах.
            const now = new Date();
            const totalSeconds = Math.max(Math.floor((targetDate.getTime() - now.getTime()) / 1000), 0);

            // Декомпозируем остаток времени в часы, минуты и секунды.
            const hours = Math.floor(totalSeconds / 3600);
            const minutes = Math.floor((totalSeconds % 3600) / 60);
            const seconds = totalSeconds % 60;

            countdownNode.textContent = `Осталось: ${hours}ч ${minutes}м ${seconds}с`;
        }

        updateCountdown();
        window.setInterval(updateCountdown, 1000);
    }

    /**
     * Копирует текст в буфер обмена и показывает alert при ошибке.
     * @param {string} value Текст для копирования.
     * @returns {Promise<void>}
     */
    async function copyToClipboard(value) {
        try {
            await navigator.clipboard.writeText(value);
        } catch (error) {
            // В fallback режиме используем старый API execCommand.
            const textarea = document.createElement("textarea");
            textarea.value = value;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand("copy");
            document.body.removeChild(textarea);
        }
    }

    // Экспортируем helper в global scope для inline кнопок templates.
    window.copyToClipboard = copyToClipboard;

    document.addEventListener("DOMContentLoaded", function () {
        initNextRunCountdown();
    });
})();
