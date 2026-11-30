document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. TAB NAVIGATION
    // ==========================================

    const navButtons = document.querySelectorAll(".nav-btn");
    const tabSections = document.querySelectorAll(".tab-section");

    navButtons.forEach(button => {
        button.addEventListener("click", () => {
            const tabName = button.dataset.tab;

            navButtons.forEach(btn => btn.classList.remove("active"));
            tabSections.forEach(section => section.classList.remove("active"));

            button.classList.add("active");

            const selectedTab = document.getElementById(`${tabName}-tab`);

            if (selectedTab) {
                selectedTab.classList.add("active");
            }
        });
    });


    // ==========================================
    // 2. THEME SETTINGS
    // ==========================================

    const themeButtons = document.querySelectorAll(".theme-btn");

    function applyTheme(themeName) {
        const allowedThemes = ["green", "blue", "orange", "purple"];

        if (!allowedThemes.includes(themeName)) {
            themeName = "green";
        }

        document.body.setAttribute("data-theme", themeName);

        themeButtons.forEach(button => {
            button.classList.toggle(
                "active",
                button.dataset.theme === themeName
            );
        });

        localStorage.setItem("vaani-theme", themeName);
    }

    themeButtons.forEach(button => {
        button.addEventListener("click", () => {
            applyTheme(button.dataset.theme);
        });
    });

    const savedTheme = localStorage.getItem("vaani-theme") || "green";
    applyTheme(savedTheme);


    // ==========================================
    // 3. PROFILE DROPDOWN
    // ==========================================

    const profileButton = document.getElementById("profile-button");
    const profileMenu = document.getElementById("profile-menu");

    function openProfileMenu() {
        if (!profileMenu || !profileButton) return;

        profileMenu.hidden = false;
        profileButton.setAttribute("aria-expanded", "true");
    }

    function closeProfileMenu() {
        if (!profileMenu || !profileButton) return;

        profileMenu.hidden = true;
        profileButton.setAttribute("aria-expanded", "false");
    }

    function toggleProfileMenu() {
        if (!profileMenu || !profileButton) return;

        const isOpen = profileButton.getAttribute("aria-expanded") === "true";

        if (isOpen) {
            closeProfileMenu();
        } else {
            openProfileMenu();
        }
    }

    if (profileButton && profileMenu) {

        profileButton.addEventListener("click", (event) => {
            event.stopPropagation();
            toggleProfileMenu();
        });

        profileMenu.addEventListener("click", (event) => {
            event.stopPropagation();
        });

        document.addEventListener("click", () => {
            closeProfileMenu();
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                closeProfileMenu();
            }
        });
    }


    // ==========================================
    // 4. PROFILE MENU ITEMS
    // ==========================================

    const accountSettingsButton =
        document.getElementById("account-settings-button");

    const languageSettingsButton =
        document.getElementById("language-settings-button");

    const voiceSettingsButton =
        document.getElementById("voice-settings-button");

    const appearanceSettingsButton =
        document.getElementById("appearance-settings-button");


    if (accountSettingsButton) {
        accountSettingsButton.addEventListener("click", () => {
            closeProfileMenu();

            alert(
                "Account Details\n\n" +
                "Your account settings page will be added in the next development step."
            );
        });
    }


    if (languageSettingsButton) {
        languageSettingsButton.addEventListener("click", () => {
            closeProfileMenu();

            alert(
                "Language Preferences\n\n" +
                "Telugu, Hindi, English and multilingual preferences will be configured here."
            );
        });
    }


    if (voiceSettingsButton) {
        voiceSettingsButton.addEventListener("click", () => {
            closeProfileMenu();

            alert(
                "Voice Settings\n\n" +
                "Voice preferences and speech options will be configured here."
            );
        });
    }


    if (appearanceSettingsButton) {
        appearanceSettingsButton.addEventListener("click", () => {
            closeProfileMenu();

            const themeStudio = document.querySelector(".theme-studio");

            if (themeStudio) {
                themeStudio.scrollIntoView({
                    behavior: "smooth",
                    block: "center"
                });
            }
        });
    }


    // ==========================================
    // 5. VOICE ASSISTANT ELEMENTS
    // ==========================================

    const micButton = document.getElementById("mic-button");
    const micIcon = document.getElementById("mic-icon");
    const voiceStatus = document.getElementById("voice-status");
    const micInstruction = document.getElementById("mic-instruction");
    const voiceResult = document.getElementById("voice-result");

    let mediaStream = null;
    let mediaRecorder = null;
    let audioChunks = [];
    let recordingTimer = null;
    let isRecording = false;

    const MAX_RECORDING_SECONDS = 30;


    // ==========================================
    // 6. VOICE UI HELPER
    // ==========================================

    function updateVoiceUI(status, instruction, result = null) {
        if (voiceStatus) voiceStatus.textContent = status;
        if (micInstruction) micInstruction.textContent = instruction;

        if (result !== null && voiceResult) {
            voiceResult.textContent = result;
        }
    }


    // ==========================================
    // 7. MICROPHONE CLEANUP
    // ==========================================

    function stopMicrophone() {
        if (mediaStream) {
            mediaStream.getTracks().forEach(track => track.stop());
            mediaStream = null;
        }
    }


    // ==========================================
    // 8. START RECORDING
    // ==========================================

    async function startRecording() {

        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            updateVoiceUI(
                "Microphone not supported",
                "Please use an updated browser such as Google Chrome."
            );
            return;
        }

        if (!window.MediaRecorder) {
            updateVoiceUI(
                "Recording not supported",
                "Your browser does not support audio recording."
            );
            return;
        }

        try {

            updateVoiceUI(
                "Requesting microphone access...",
                "Please allow microphone access in your browser."
            );

            mediaStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            audioChunks = [];

            let mimeType = "";

            const supportedMimeTypes = [
                "audio/webm;codecs=opus",
                "audio/webm",
                "audio/mp4",
                "audio/ogg;codecs=opus",
                "audio/ogg"
            ];

            for (const type of supportedMimeTypes) {
                if (MediaRecorder.isTypeSupported(type)) {
                    mimeType = type;
                    break;
                }
            }

            mediaRecorder = mimeType
                ? new MediaRecorder(mediaStream, { mimeType })
                : new MediaRecorder(mediaStream);

            mediaRecorder.ondataavailable = event => {
                if (event.data && event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };

            mediaRecorder.onstop = async () => {

                clearTimeout(recordingTimer);

                const audioBlob = new Blob(audioChunks, {
                    type: mediaRecorder.mimeType || "audio/webm"
                });

                stopMicrophone();

                if (micButton) micButton.disabled = true;
                if (micButton) micButton.classList.remove("recording");
                if (micIcon) micIcon.textContent = "⏳";

                updateVoiceUI(
                    "Processing your voice...",
                    "Transcribing and understanding your command.",
                    "Sending audio for transcription..."
                );

                await sendAudioForTranscription(audioBlob);
            };

            mediaRecorder.onerror = () => {
                clearTimeout(recordingTimer);
                stopMicrophone();

                isRecording = false;

                if (micButton) micButton.disabled = false;
                if (micButton) micButton.classList.remove("recording");
                if (micIcon) micIcon.textContent = "🎙️";

                updateVoiceUI(
                    "Recording error",
                    "Something went wrong while recording. Please try again."
                );
            };

            mediaRecorder.start();

            isRecording = true;

            if (micButton) micButton.classList.add("recording");
            if (micIcon) micIcon.textContent = "⏹️";

            updateVoiceUI(
                "Listening...",
                "Speak now. Tap the microphone again to stop."
            );

            recordingTimer = setTimeout(() => {
                if (isRecording && mediaRecorder &&
                    mediaRecorder.state === "recording") {
                    stopRecording();
                }
            }, MAX_RECORDING_SECONDS * 1000);

        } catch (error) {

            stopMicrophone();

            isRecording = false;

            if (micButton) micButton.disabled = false;
            if (micButton) micButton.classList.remove("recording");
            if (micIcon) micIcon.textContent = "🎙️";

            if (error.name === "NotAllowedError") {
                updateVoiceUI(
                    "Microphone permission denied",
                    "Allow microphone access from your browser's address bar and try again."
                );
            } else if (error.name === "NotFoundError") {
                updateVoiceUI(
                    "Microphone not found",
                    "Connect a microphone or headset and try again."
                );
            } else {
                updateVoiceUI(
                    "Unable to start recording",
                    "Check your microphone and try again."
                );
            }

            console.error("Microphone error:", error.name);
        }
    }


    // ==========================================
    // 9. STOP RECORDING
    // ==========================================

    function stopRecording() {

        if (recordingTimer) {
            clearTimeout(recordingTimer);
            recordingTimer = null;
        }

        if (mediaRecorder && mediaRecorder.state === "recording") {
            isRecording = false;
            mediaRecorder.stop();
        }
    }


    // ==========================================
    // 10. AI INTENT DISPLAY HELPERS
    // ==========================================

    function formatIntentName(intentName) {

        const intentNames = {
            sale: "Cash Sale",
            credit_sale: "Credit Sale (Udhar)",
            payment_received: "Payment Received",
            expense: "Business Expense",
            stock_purchase: "Stock Purchase",
            stock_adjustment: "Stock Adjustment",
            business_query: "Business Query",
            unknown: "Not Understood"
        };

        return intentNames[intentName] || intentName || "Unknown";
    }


    function formatIntentResult(transcript, languageCode, intentData) {

        const lines = [];

        lines.push("🗣️ You said:");
        lines.push(transcript);

        if (languageCode) {
            lines.push("");
            lines.push(`Language detected: ${languageCode}`);
        }

        lines.push("");
        lines.push("🧠 VAANI UNDERSTOOD");
        lines.push("--------------------------------");

        lines.push(`Action: ${formatIntentName(intentData.intent)}`);

        if (intentData.customer) {
            lines.push(`Customer: ${intentData.customer}`);
        }

        if (intentData.item) {
            lines.push(`Item: ${intentData.item}`);
        }

        if (intentData.amount !== null &&
            intentData.amount !== undefined) {
            lines.push(`Amount: ₹${intentData.amount}`);
        }

        if (intentData.quantity !== null &&
            intentData.quantity !== undefined) {
            const unit = intentData.unit || "";
            lines.push(`Quantity: ${intentData.quantity} ${unit}`.trim());
        }

        if (intentData.payment_method) {
            lines.push(`Payment method: ${intentData.payment_method}`);
        }

        if (intentData.description) {
            lines.push(`Description: ${intentData.description}`);
        }

        if (intentData.missing_info &&
            intentData.missing_info.length > 0) {

            lines.push("");
            lines.push("⚠️ More information needed:");

            intentData.missing_info.forEach(info => {
                lines.push(`• ${info}`);
            });
        }

        if (intentData.confidence !== undefined &&
            intentData.confidence !== null) {

            const confidencePercent = Math.round(
                Number(intentData.confidence) * 100
            );

            lines.push("");
            lines.push(`AI confidence: ${confidencePercent}%`);
        }

        lines.push("");
        lines.push("ℹ️ This is only an interpretation.");

        return lines.join("\n");
    }


    // ==========================================
    // 11. TRANSACTION REVIEW UI
    // ==========================================

    const transactionIntents = [
        "sale",
        "credit_sale",
        "payment_received",
        "expense",
        "stock_purchase",
        "stock_adjustment"
    ];

    function createReviewField(container, label, key, value, type = "text") {
        const wrapper = document.createElement("div");
        wrapper.style.marginBottom = "12px";

        const labelElement = document.createElement("label");
        labelElement.textContent = label;
        labelElement.style.display = "block";
        labelElement.style.fontWeight = "600";
        labelElement.style.marginBottom = "5px";

        const input = document.createElement("input");
        input.type = type;
        input.dataset.field = key;
        input.value = value ?? "";
        input.style.width = "100%";
        input.style.boxSizing = "border-box";
        input.style.padding = "10px";
        input.style.borderRadius = "8px";
        input.style.border = "1px solid #ccc";

        if (type === "number") {
            input.step = "any";
        }

        wrapper.appendChild(labelElement);
        wrapper.appendChild(input);
        container.appendChild(wrapper);

        return input;
    }


    function buildTransactionReview(intentData) {

        // Queries are not transactions.
        if (!transactionIntents.includes(intentData.intent)) {
            return null;
        }

        // Incomplete AI interpretations cannot be saved.
        if (intentData.missing_info &&
            intentData.missing_info.length > 0) {
            return null;
        }

        const card = document.createElement("div");
        card.style.marginTop = "20px";
        card.style.padding = "18px";
        card.style.border = "1px solid #d5d9df";
        card.style.borderRadius = "14px";
        card.style.background = "var(--card-bg, #ffffff)";
        card.style.color = "var(--text-color, #222222)";

        const title = document.createElement("h3");
        title.textContent = "Review Transaction";
        title.style.marginTop = "0";
        card.appendChild(title);

        const note = document.createElement("p");
        note.textContent =
            "Check the details below. Nothing is saved until you press Confirm & Save.";
        note.style.fontSize = "14px";
        card.appendChild(note);

        const form = document.createElement("div");
        card.appendChild(form);

        const typeDisplay = document.createElement("p");
        typeDisplay.textContent =
            `Transaction: ${formatIntentName(intentData.intent)}`;
        typeDisplay.style.fontWeight = "600";
        form.appendChild(typeDisplay);

        const fields = {};

        if (intentData.customer !== undefined ||
            ["credit_sale", "payment_received"].includes(intentData.intent)) {
            fields.customer = createReviewField(
                form, "Customer", "customer", intentData.customer || ""
            );
        }

        if (intentData.item !== undefined ||
            ["stock_purchase", "stock_adjustment"].includes(intentData.intent)) {
            fields.item = createReviewField(
                form, "Item / Product", "item", intentData.item || ""
            );
        }

        if (intentData.amount !== undefined ||
            ["sale", "credit_sale", "payment_received",
                "expense", "stock_purchase"].includes(intentData.intent)) {
            fields.amount = createReviewField(
                form, "Amount (₹)", "amount",
                intentData.amount ?? "", "number"
            );
        }

        if (intentData.quantity !== undefined ||
            ["stock_purchase", "stock_adjustment"].includes(intentData.intent)) {
            fields.quantity = createReviewField(
                form, "Quantity", "quantity",
                intentData.quantity ?? "", "number"
            );
        }

        if (intentData.unit !== undefined ||
            ["stock_purchase", "stock_adjustment"].includes(intentData.intent)) {
            fields.unit = createReviewField(
                form, "Unit (kg, pieces, litres, etc.)", "unit",
                intentData.unit || ""
            );
        }

        if (intentData.payment_method !== undefined ||
            intentData.intent === "sale") {
            fields.payment_method = createReviewField(
                form, "Payment Method", "payment_method",
                intentData.payment_method || ""
            );
        }

        if (intentData.description !== undefined ||
            intentData.intent === "expense") {
            fields.description = createReviewField(
                form, "Description", "description",
                intentData.description || ""
            );
        }

        // Review buttons
        const buttonContainer = document.createElement("div");
        buttonContainer.style.display = "flex";
        buttonContainer.style.flexWrap = "wrap";
        buttonContainer.style.gap = "10px";
        buttonContainer.style.marginTop = "16px";

        const confirmButton = document.createElement("button");
        confirmButton.type = "button";
        confirmButton.textContent = "✅ Confirm & Save";
        confirmButton.style.padding = "12px 18px";
        confirmButton.style.border = "none";
        confirmButton.style.borderRadius = "8px";
        confirmButton.style.cursor = "pointer";
        confirmButton.style.fontWeight = "600";
        confirmButton.style.background = "#198754";
        confirmButton.style.color = "#ffffff";

        const cancelButton = document.createElement("button");
        cancelButton.type = "button";
        cancelButton.textContent = "Cancel";
        cancelButton.style.padding = "12px 18px";
        cancelButton.style.border = "1px solid #999";
        cancelButton.style.borderRadius = "8px";
        cancelButton.style.cursor = "pointer";

        buttonContainer.appendChild(confirmButton);
        buttonContainer.appendChild(cancelButton);
        card.appendChild(buttonContainer);

        const message = document.createElement("p");
        message.style.marginTop = "12px";
        message.style.fontWeight = "600";
        card.appendChild(message);

        // Cancel discards this draft.
        cancelButton.addEventListener("click", () => {
            card.remove();

            updateVoiceUI(
                "Transaction cancelled",
                "The transaction was not saved.",
                "❌ Transaction cancelled.\nNo financial transaction was saved."
            );
        });


        // ==========================================
        // CONFIRM AND SAVE TRANSACTION
        // ==========================================

        confirmButton.addEventListener("click", async () => {

            confirmButton.disabled = true;
            cancelButton.disabled = true;
            confirmButton.textContent = "⏳ Saving...";
            message.textContent = "Saving your confirmed transaction...";

            const transaction = {
                intent: intentData.intent
            };

            Object.entries(fields).forEach(([key, input]) => {
                const value = input.value.trim();

                if (key === "amount" || key === "quantity") {
                    transaction[key] = value === "" ? null : Number(value);
                } else {
                    transaction[key] = value || null;
                }
            });

            // Remove empty fields.
            Object.keys(transaction).forEach(key => {
                if (transaction[key] === null || transaction[key] === "") {
                    delete transaction[key];
                }
            });

            const csrfToken = document.querySelector(
                'meta[name="csrf-token"]'
            )?.content;

            try {

                const response = await fetch("/api/transactions/confirm", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        ...(csrfToken ? { "X-CSRFToken": csrfToken } : {})
                    },
                    credentials: "same-origin",
                    body: JSON.stringify({
                        confirmed: true,
                        transaction: transaction
                    })
                });

                const data = await response.json();

                if (!response.ok || !data.success) {
                    throw new Error(
                        data.error || "Transaction could not be saved."
                    );
                }

                // Success: preserve the review card.
                confirmButton.textContent = "✅ Saved";
                message.textContent = "Transaction saved successfully!";
                message.style.color = "#198754";

                // Lock the fields after saving.
                Object.values(fields).forEach(input => {
                    input.disabled = true;
                });

                cancelButton.remove();
                buttonContainer.style.pointerEvents = "none";

                // IMPORTANT: Update status text only.
                // Do not replace voiceResult, because it contains the review card.
                if (voiceStatus) {
                    voiceStatus.textContent = "Transaction saved successfully!";
                }

                if (micInstruction) {
                    micInstruction.textContent = "Your ledger has been updated.";
                }

                console.log("Transaction saved:", data);

            } catch (error) {

                console.error("Transaction save error:", error);

                confirmButton.disabled = false;
                cancelButton.disabled = false;
                confirmButton.textContent = "✅ Confirm & Save";

                message.textContent =
                    `Save failed: ${error.message}. Please check and try again.`;

                message.style.color = "#dc3545";
            }
        });

        return card;
    }


    // ==========================================
    // 12. SEND TRANSCRIPT TO AI UNDERSTANDING
    // ==========================================

    async function understandTranscript(transcript, languageCode) {

        const csrfToken = document.querySelector(
            'meta[name="csrf-token"]'
        )?.content;

        updateVoiceUI(
            "AI analyzing your command...",
            "Identifying the business action and details.",
            `You said:\n${transcript}\n\n🧠 Vaani AI is analyzing your command...`
        );

        try {

            const response = await fetch("/api/understand", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    ...(csrfToken ? { "X-CSRFToken": csrfToken } : {})
                },
                credentials: "same-origin",
                body: JSON.stringify({
                    transcript: transcript
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "AI understanding failed.");
            }

            if (!data.success || !data.intent) {
                throw new Error("AI returned an invalid response.");
            }

            const resultText = formatIntentResult(
                transcript,
                languageCode,
                data.intent
            );

            updateVoiceUI(
                "Command understood!",
                "Review what Vaani understood. Nothing has been saved yet.",
                resultText
            );

            // Add a review card only for complete transaction intents.
            const reviewCard = buildTransactionReview(data.intent);

            if (reviewCard && voiceResult) {
                voiceResult.appendChild(reviewCard);
            }

            if (transactionIntents.includes(data.intent.intent)) {

                if (reviewCard) {

                    updateVoiceUI(
                        "Transaction ready for review",
                        "Check the details and press Confirm & Save only if correct."
                    );

                } else {

                    updateVoiceUI(
                        "More details required",
                        "The AI interpretation is incomplete. No transaction can be saved yet."
                    );

                    if (voiceResult) {
                        const warning = document.createElement("p");
                        warning.textContent =
                            "⚠️ Vaani needs more information before this transaction can be saved. Please give another voice command with the missing details.";
                        warning.style.color = "#b45309";
                        warning.style.fontWeight = "600";
                        voiceResult.appendChild(warning);
                    }
                }
            }

            console.log("AI intent result:", data.intent);

        } catch (error) {

            console.error("AI understanding error:", error);

            updateVoiceUI(
                "Transcript ready — AI understanding failed",
                "Your speech was recognized, but AI analysis could not complete. Try again.",
                `🗣️ You said:\n${transcript}\n\n` +
                (languageCode ? `Language: ${languageCode}\n\n` : "") +
                `⚠️ AI understanding error:\n${error.message}\n\n` +
                "Your transcript was received successfully.\n" +
                "No transaction has been saved."
            );
        }
    }


    // ==========================================
    // 13. SEND AUDIO TO FLASK / SARVAM
    // ==========================================

    async function sendAudioForTranscription(audioBlob) {

        try {

            if (!audioBlob || audioBlob.size === 0) {
                updateVoiceUI(
                    "No audio recorded",
                    "Please speak for a few seconds and try again."
                );
                return;
            }

            const formData = new FormData();

            let extension = "webm";

            if (audioBlob.type.includes("mp4")) {
                extension = "mp4";
            } else if (audioBlob.type.includes("ogg")) {
                extension = "ogg";
            } else if (audioBlob.type.includes("wav")) {
                extension = "wav";
            }

            formData.append(
                "audio",
                audioBlob,
                `recording.${extension}`
            );

            const csrfToken = document.querySelector(
                'meta[name="csrf-token"]'
            )?.content;

            if (csrfToken) {
                formData.append("csrf_token", csrfToken);
            }

            const response = await fetch("/api/transcribe", {
                method: "POST",
                body: formData,
                credentials: "same-origin"
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Transcription failed.");
            }

            const transcript = data.transcript || "";
            const languageCode = data.language_code || "";

            if (!transcript.trim()) {
                updateVoiceUI(
                    "No speech detected",
                    "Try speaking a little louder or closer to the microphone.",
                    "No text was detected in your audio."
                );
                return;
            }

            // Transcribe first, then analyze.
            // Saving requires an explicit confirmation.
            await understandTranscript(transcript, languageCode);

        } catch (error) {

            console.error("Transcription error:", error.message);

            updateVoiceUI(
                "Transcription failed",
                "Please check your internet connection and try again.",
                error.message || "Could not transcribe your recording."
            );

        } finally {

            stopMicrophone();

            isRecording = false;

            if (micButton) micButton.disabled = false;
            if (micButton) micButton.classList.remove("recording");
            if (micIcon) micIcon.textContent = "🎙️";
        }
    }


    // ==========================================
    // 14. MICROPHONE BUTTON
    // ==========================================

    if (micButton) {
        micButton.addEventListener("click", () => {

            if (isRecording) {
                stopRecording();
            } else {
                startRecording();
            }

        });
    }


    // ==========================================
    // 15. QUICK ACTIONS
    // ==========================================

    const quickActionButtons = document.querySelectorAll(".quick-action");

    quickActionButtons.forEach(button => {

        button.addEventListener("click", () => {

            const action = button.dataset.action;

            const messages = {
                sale: "Speak to Vaani to record a cash sale. You can review and confirm it before saving.",
                payment: "Speak to Vaani to record a customer payment. It will ask you to confirm before saving.",
                credit: "Speak to Vaani to record a customer credit sale. You can review it before saving.",
                stock: "Speak to Vaani to record a stock purchase. Review the item and quantity before saving."
            };

            updateVoiceUI(
                "Quick action selected",
                "The voice assistant is ready for your next command.",
                messages[action] || "Choose a voice command to get started."
            );

            const voiceTabButton = document.querySelector('[data-tab="voice"]');

            if (voiceTabButton) {
                voiceTabButton.click();
            }

        });

    });


    // ==========================================
    // 16. INITIAL STATE
    // ==========================================

    updateVoiceUI(
        "Ready to listen",
        "Tap the microphone and speak naturally.",
        "Your conversation will appear here."
    );

    console.log("Vaani Ledger frontend initialized successfully.");
    // ==========================================
    // 17. BUSINESS RECORDS DASHBOARD
    // ==========================================

    const recordsList = document.getElementById("records-list");
    const totalSalesElement = document.getElementById("total-sales");
    const totalPaymentsElement = document.getElementById("total-payments");
    const totalCreditElement = document.getElementById("total-credit");

    let recordsLoaded = false;
        let allTransactions = [];

    const recordsSearch = document.getElementById("records-search");
    const recordsTypeFilter = document.getElementById("records-type-filter");
    const recordsDateFrom = document.getElementById("records-date-from");
    const recordsDateTo = document.getElementById("records-date-to");
    const clearRecordsFilters = document.getElementById("clear-records-filters");

    // Safely display user-entered text inside HTML
    function escapeHTML(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // Convert transaction date to YYYY-MM-DD for date filtering
    function getTransactionDate(transaction) {
        if (!transaction.created_at) return "";

        const date = new Date(transaction.created_at);

        if (isNaN(date.getTime())) return "";

        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, "0");
        const day = String(date.getDate()).padStart(2, "0");

        return `${year}-${month}-${day}`;
    }

    // Apply search, type, and date filters
    function filterBusinessRecords() {
        const searchText = (recordsSearch?.value || "").trim().toLowerCase();
        const selectedType = recordsTypeFilter?.value || "all";
        const dateFrom = recordsDateFrom?.value || "";
        const dateTo = recordsDateTo?.value || "";

        const filteredTransactions = allTransactions.filter(transaction => {

            const searchableText = [
                transaction.item_name,
                transaction.customer_name,
                transaction.description,
                transaction.transaction_type,
                transaction.payment_method,
                transaction.amount
            ].join(" ").toLowerCase();

            const matchesSearch = searchableText.includes(searchText);

            const matchesType =
                selectedType === "all" ||
                transaction.transaction_type === selectedType;

            const transactionDate = getTransactionDate(transaction);

            const matchesFrom =
                !dateFrom || (transactionDate && transactionDate >= dateFrom);

            const matchesTo =
                !dateTo || (transactionDate && transactionDate <= dateTo);

            return matchesSearch && matchesType && matchesFrom && matchesTo;
        });

        renderBusinessRecords(filteredTransactions);
    }

    // Render transaction cards
    function renderBusinessRecords(transactions) {

        if (!recordsList) return;

        if (transactions.length === 0) {
            recordsList.innerHTML = `
                <p class="empty-message">
                    No transactions match your filters.
                </p>
            `;
            return;
        }

        recordsList.innerHTML = transactions.map(transaction => {

            const type = transaction.transaction_type;
            const amount = Number(transaction.amount) || 0;
            const item = escapeHTML(transaction.item_name || "Business transaction");
            const quantity = transaction.quantity;
            const customer = escapeHTML(transaction.customer_name || "");
            const paymentMethod = escapeHTML(transaction.payment_method || "");
            const description = escapeHTML(transaction.description || "");
            const unit = escapeHTML(transaction.unit || "");
            const date = escapeHTML(formatTransactionDate(transaction.created_at));

            return `
                <div class="record-card transaction-record">

                    <div class="transaction-record-header">
                        <h3>${escapeHTML(formatTransactionType(type))}</h3>
                        <strong>${formatCurrency(amount)}</strong>
                    </div>

                    <p><strong>Item:</strong> ${item}</p>

                    ${quantity != null && quantity !== ""
                        ? `<p><strong>Quantity:</strong> ${escapeHTML(quantity)}${unit ? " " + unit : ""}</p>`
                        : ""
                    }

                    ${customer
                        ? `<p><strong>Customer:</strong> ${customer}</p>`
                        : ""
                    }

                    ${paymentMethod
                        ? `<p><strong>Payment:</strong> ${paymentMethod}</p>`
                        : ""
                    }

                    ${description
                        ? `<p class="transaction-description">${description}</p>`
                        : ""
                    }

                    <p class="transaction-date">${date}</p>

                </div>
            `;
        }).join("");
    }

    // Connect filter controls
    [recordsSearch, recordsTypeFilter, recordsDateFrom, recordsDateTo]
        .forEach(element => {
            if (element) {
                element.addEventListener("input", filterBusinessRecords);
                element.addEventListener("change", filterBusinessRecords);
            }
        });

    if (clearRecordsFilters) {
        clearRecordsFilters.addEventListener("click", () => {
            if (recordsSearch) recordsSearch.value = "";
            if (recordsTypeFilter) recordsTypeFilter.value = "all";
            if (recordsDateFrom) recordsDateFrom.value = "";
            if (recordsDateTo) recordsDateTo.value = "";

            filterBusinessRecords();
        });
    }

    // Create refresh button
    const recordsTab = document.getElementById("records-tab");

    if (recordsTab && recordsList) {
        const refreshButton = document.createElement("button");

        refreshButton.id = "refresh-records";
        refreshButton.className = "quick-action-btn";
        refreshButton.textContent = "↻ Refresh Records";

        recordsTab.insertBefore(refreshButton, recordsList);

        refreshButton.addEventListener("click", () => {
            loadBusinessRecords();
        });
    }

    // Format Indian currency
    function formatCurrency(amount) {
        return new Intl.NumberFormat("en-IN", {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        }).format(Number(amount) || 0);
    }

    // Format transaction type
    function formatTransactionType(type) {
        const labels = {
            sale: "Cash Sale",
            credit_sale: "Credit Sale",
            payment_received: "Payment Received",
            expense: "Expense",
            stock_purchase: "Stock Purchase",
            stock_adjustment: "Stock Adjustment"
        };

        return labels[type] || type.replace(/_/g, " ");
    }

    // Format transaction date
    function formatTransactionDate(dateString) {
        if (!dateString) return "Date unavailable";

        const date = new Date(dateString);

        if (isNaN(date.getTime())) return dateString;

        return date.toLocaleString("en-IN", {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    // Load business records from the database
    async function loadBusinessRecords() {

        if (!recordsList) return;

        recordsList.innerHTML = `
            <p class="empty-message">Loading your business records...</p>
        `;

        const refreshButton = document.getElementById("refresh-records");

        if (refreshButton) {
            refreshButton.disabled = true;
            refreshButton.textContent = "Loading...";
        }

        try {
            const response = await fetch("/api/transactions");
            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Failed to load transactions.");
            }

            const transactions = data.transactions || [];

            // Calculate totals
            let sales = 0;
            let payments = 0;
            let creditSales = 0;

            transactions.forEach(transaction => {

                const amount = Number(transaction.amount) || 0;

                if (
                    transaction.transaction_type === "sale" ||
                    transaction.transaction_type === "credit_sale"
                ) {
                    sales += amount;
                }

                if (transaction.transaction_type === "credit_sale") {
                    creditSales += amount;
                }

                if (transaction.transaction_type === "payment_received") {
                    payments += amount;
                }
            });

            // Summary cards
            if (totalSalesElement) {
                totalSalesElement.textContent = formatCurrency(sales);
            }

            if (totalPaymentsElement) {
                totalPaymentsElement.textContent = formatCurrency(payments);
            }

            // Outstanding credit = credit sales - received payments
            const outstandingCredit = Math.max(0, creditSales - payments);

            if (totalCreditElement) {
                totalCreditElement.textContent = formatCurrency(outstandingCredit);
            }

            // Empty state
            if (transactions.length === 0) {
                allTransactions = [];
                recordsList.innerHTML = `
                    <p class="empty-message">
                        No transactions yet. Record your first transaction using Vaani.
                    </p>
                `;

                recordsLoaded = true;
                return;
            }


            // Sort newest transactions first
            transactions.sort((a, b) => {
                return new Date(b.created_at) - new Date(a.created_at);
            });

            // Keep a copy for search and filtering
            allTransactions = transactions;

            // Display using current filter settings
            filterBusinessRecords();

            recordsLoaded = true;

            console.log("Business records loaded:", transactions.length);

        } catch (error) {

            console.error("Records loading error:", error);

            recordsList.innerHTML = `
                <p class="empty-message">
                    Unable to load business records.
                    Please try refreshing.
                </p>
            `;

        } finally {

            if (refreshButton) {
                refreshButton.disabled = false;
                refreshButton.textContent = "↻ Refresh Records";
            }
        }
    }

    // Load records when Records tab is selected
    document.querySelectorAll('[data-tab="records"]').forEach(button => {

        button.addEventListener("click", () => {
            loadBusinessRecords();
        });

    });

    // ==========================================
    // END BUSINESS RECORDS DASHBOARD
    // ==========================================
    });