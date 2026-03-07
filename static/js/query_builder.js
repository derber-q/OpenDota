/* Логика UX конструктора запросов: preview, конфликты параметров, импорт из БД и multi-аргументы. */
(function () {
    "use strict";

    /**
     * Получает CSRF токен из скрытого инпута формы.
     * @param {HTMLFormElement} form Форма конструктора.
     * @returns {string} CSRF token.
     */
    function getCsrfToken(form) {
        const tokenInput = form.querySelector("input[name='csrfmiddlewaretoken']");
        return tokenInput ? tokenInput.value : "";
    }

    /**
     * Проверяет, есть ли у параметра хотя бы одно непустое значение.
     * @param {HTMLElement} paramItem DOM-элемент блока параметра.
     * @returns {boolean} true, если значение введено.
     */
    function hasValue(paramItem) {
        const inputs = paramItem.querySelectorAll("input[data-param-input], select[data-param-input], textarea[data-param-input]");
        for (const input of inputs) {
            if (String(input.value || "").trim() !== "") {
                return true;
            }
        }
        return false;
    }

    /**
     * Добавляет новую строку ввода для multi-параметра.
     * @param {HTMLElement} paramItem Блок параметра.
     * @returns {void}
     */
    function addValueRow(paramItem) {
        const templateNode = paramItem.querySelector("template.js-multi-template");
        const valuesContainer = paramItem.querySelector(".js-param-values");
        if (!templateNode || !valuesContainer) {
            return;
        }
        const fragment = templateNode.content.cloneNode(true);
        valuesContainer.appendChild(fragment);
    }

    /**
     * Применяет правила конфликтов/зависимостей между параметрами на клиенте.
     * @param {HTMLFormElement} form Форма конструктора.
     * @returns {void}
     */
    function applyConstraints(form) {
        const paramItems = Array.from(form.querySelectorAll(".param-item"));
        const byId = new Map();

        // Собираем мапу параметров по id для быстрого поиска целевых блоков.
        paramItems.forEach((item) => {
            const id = item.dataset.paramId;
            if (id) {
                byId.set(id, item);
            }
        });

        // Сначала снимаем все принудительные блокировки.
        paramItems.forEach((item) => {
            item.classList.remove("disabled-by-conflict");
            item.querySelectorAll("input, select, textarea, button.js-add-value").forEach((node) => {
                if (node.dataset.permanentDisabled !== "1") {
                    node.disabled = false;
                }
            });
        });

        // Затем повторно применяем ограничения для заполненных source параметров.
        paramItems.forEach((sourceItem) => {
            if (!hasValue(sourceItem)) {
                return;
            }

            const rawConflicts = sourceItem.dataset.conflicts || "";
            const conflictIds = rawConflicts.split(",").map((value) => value.trim()).filter(Boolean);

            conflictIds.forEach((targetId) => {
                const targetItem = byId.get(targetId);
                if (!targetItem) {
                    return;
                }
                targetItem.classList.add("disabled-by-conflict");
                targetItem.querySelectorAll("input, select, textarea, button.js-add-value").forEach((node) => {
                    if (node.dataset.permanentDisabled !== "1") {
                        node.disabled = true;
                    }
                });
            });
        });
    }

    /**
     * Проверяет required-параметры и включает/выключает кнопку выполнения.
     * @param {HTMLFormElement} form Форма конструктора.
     * @returns {void}
     */
    function updateExecuteAvailability(form) {
        const requiredItems = form.querySelectorAll(".param-item.required");
        let isValid = true;

        requiredItems.forEach((item) => {
            if (item.classList.contains("disabled-by-conflict")) {
                return;
            }
            if (!hasValue(item)) {
                isValid = false;
            }
        });

        const executeButton = form.querySelector("button[data-role='execute']");
        if (executeButton) {
            executeButton.disabled = !isValid;
        }
    }

    /**
     * Выполняет серверный preview запроса и обновляет блок предпросмотра.
     * @param {HTMLFormElement} form Форма конструктора.
     * @returns {Promise<void>}
     */
    async function updatePreview(form) {
        const previewUrlNode = document.getElementById("preview-url");
        const previewErrorNode = document.getElementById("preview-errors");
        if (!previewUrlNode || !previewErrorNode) {
            return;
        }

        // Готовим payload формы для preview endpoint-а.
        const payload = new FormData(form);
        try {
            const response = await fetch(form.dataset.previewUrl, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCsrfToken(form),
                },
                body: payload,
            });

            const data = await response.json();
            if (response.ok && data.ok) {
                previewUrlNode.textContent = data.preview_url;
                previewErrorNode.textContent = "";
                return;
            }

            const errorText = JSON.stringify(data.errors || data.error || "Ошибка валидации", null, 2);
            previewErrorNode.textContent = errorText;
            previewUrlNode.textContent = "Предпросмотр недоступен до исправления ошибок";
        } catch (error) {
            previewErrorNode.textContent = "Ошибка связи с сервером предпросмотра.";
            previewUrlNode.textContent = "Предпросмотр временно недоступен";
        }
    }

    /**
     * Загружает prefill значения шаблона в форму параметров.
     * @param {HTMLFormElement} form Форма конструктора.
     * @returns {void}
     */
    function applyPrefillValues(form) {
        const node = document.getElementById("prefill-values-json");
        if (!node) {
            return;
        }

        let prefillValues = {};
        try {
            prefillValues = JSON.parse(node.textContent || "{}");
        } catch (error) {
            return;
        }

        Object.entries(prefillValues).forEach(([fieldName, values]) => {
            const targets = form.querySelectorAll(`[name='${fieldName}']`);
            if (targets.length === 0) {
                return;
            }

            const valueList = Array.isArray(values) ? values : [values];
            const paramItem = targets[0].closest(".param-item");
            if (!paramItem) {
                return;
            }

            let currentCount = form.querySelectorAll(`[name='${fieldName}']`).length;
            while (currentCount < valueList.length) {
                addValueRow(paramItem);
                currentCount = form.querySelectorAll(`[name='${fieldName}']`).length;
            }

            const refreshedTargets = form.querySelectorAll(`[name='${fieldName}']`);
            valueList.forEach((value, index) => {
                if (refreshedTargets[index]) {
                    refreshedTargets[index].value = value;
                }
            });
        });
    }

    /**
     * Инициализирует диалог импорта значений из сохраненных dataset-ов.
     * @param {HTMLFormElement} form Форма конструктора.
     * @returns {void}
     */
    function initImportModal(form) {
        const modal = document.getElementById("import-modal");
        if (!modal) {
            return;
        }

        const targetInput = modal.querySelector("input[name='target_param_id']");
        const openButtons = form.querySelectorAll("button.js-open-import");
        const closeButtons = modal.querySelectorAll("button.js-close-import");
        const importButton = modal.querySelector("button#import-fetch-values");

        openButtons.forEach((button) => {
            button.addEventListener("click", () => {
                targetInput.value = button.dataset.paramId || "";
                modal.hidden = false;
            });
        });

        closeButtons.forEach((button) => {
            button.addEventListener("click", () => {
                modal.hidden = true;
            });
        });

        importButton?.addEventListener("click", async () => {
            const datasetId = modal.querySelector("select[name='dataset_id']")?.value || "";
            const jsonPath = modal.querySelector("input[name='json_path']")?.value || "";
            const expectedType = modal.querySelector("select[name='expected_type']")?.value || "string";
            const targetParamId = targetInput.value;
            const messageNode = modal.querySelector(".import-message");

            const payload = new URLSearchParams();
            payload.set("dataset_id", datasetId);
            payload.set("json_path", jsonPath);
            payload.set("expected_type", expectedType);

            const response = await fetch(modal.dataset.extractUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-CSRFToken": getCsrfToken(form),
                },
                body: payload.toString(),
            });
            const data = await response.json();
            if (!response.ok || !data.ok) {
                messageNode.textContent = data.error || "Ошибка импорта значений";
                messageNode.classList.add("error-text");
                return;
            }

            const values = Array.isArray(data.values) ? data.values : [data.values];
            const paramItem = form.querySelector(`.param-item[data-param-id='${targetParamId}']`);
            if (!paramItem) {
                messageNode.textContent = "Целевой параметр не найден";
                return;
            }

            const fieldName = `param_${targetParamId}`;
            let inputs = paramItem.querySelectorAll(`[name='${fieldName}']`);
            while (inputs.length < values.length) {
                addValueRow(paramItem);
                inputs = paramItem.querySelectorAll(`[name='${fieldName}']`);
            }

            values.forEach((value, index) => {
                if (inputs[index]) {
                    inputs[index].value = String(value);
                }
            });

            messageNode.textContent = `Импортировано значений: ${values.length}`;
            messageNode.classList.remove("error-text");
            modal.hidden = true;

            applyConstraints(form);
            updateExecuteAvailability(form);
            updatePreview(form);
        });
    }

    /**
     * Инициализирует работу конструктора запросов на странице.
     * @returns {void}
     */
    function initBuilderPage() {
        const form = document.getElementById("query-builder-form");
        if (!form) {
            return;
        }

        applyPrefillValues(form);
        applyConstraints(form);
        updateExecuteAvailability(form);

        // Обработчики добавления строк для multi-значений.
        form.querySelectorAll("button.js-add-value").forEach((button) => {
            button.addEventListener("click", () => {
                const paramItem = button.closest(".param-item");
                if (paramItem) {
                    addValueRow(paramItem);
                }
            });
        });

        // Обработчик удаления строки multi-значения.
        form.addEventListener("click", (event) => {
            const target = event.target;
            if (!(target instanceof HTMLElement)) {
                return;
            }
            if (!target.classList.contains("js-remove-value")) {
                return;
            }

            const row = target.closest(".js-value-row");
            const container = target.closest(".js-param-values");
            if (!row || !container) {
                return;
            }

            // Минимум одна строка должна оставаться в контейнере параметра.
            if (container.querySelectorAll(".js-value-row").length <= 1) {
                const input = row.querySelector("input, textarea, select");
                if (input) {
                    input.value = "";
                }
                return;
            }

            row.remove();
            applyConstraints(form);
            updateExecuteAvailability(form);
            updatePreview(form);
        });

        // Debounce обновления preview при вводе параметров.
        let debounceTimer = null;
        form.addEventListener("input", () => {
            applyConstraints(form);
            updateExecuteAvailability(form);
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => updatePreview(form), 250);
        });

        form.addEventListener("change", () => {
            applyConstraints(form);
            updateExecuteAvailability(form);
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => updatePreview(form), 200);
        });

        // Инициализация стартового preview после рендера страницы.
        updatePreview(form);

        // Инициализация модального импорта значений из сохраненных dataset-ов.
        initImportModal(form);

        // Обработчик копирования preview URL.
        const copyButton = document.getElementById("copy-preview-url");
        copyButton?.addEventListener("click", async () => {
            const previewUrl = document.getElementById("preview-url")?.textContent || "";
            await window.copyToClipboard(previewUrl.trim());
        });
    }

    document.addEventListener("DOMContentLoaded", initBuilderPage);
})();
