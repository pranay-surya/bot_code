// Generate a unique session ID for the browser chat session
const SESSION_ID = "SES-" + Math.random().toString(36).substring(2, 8).toUpperCase();
let cachedLeads = [];

/**
 * Switches between Client Portal and Admin Dashboard views
 */
function switchView(viewName) {
    const clientView = document.getElementById("view-client");
    const adminView = document.getElementById("view-admin");
    const tabClient = document.getElementById("tab-client");
    const tabAdmin = document.getElementById("tab-admin");

    if (viewName === "client") {
        clientView.classList.add("active");
        adminView.classList.remove("active");
        tabClient.classList.add("active");
        tabAdmin.classList.remove("active");
    } else {
        clientView.classList.remove("active");
        adminView.classList.add("active");
        tabClient.classList.remove("active");
        tabAdmin.classList.add("active");
        loadAdminDashboard();
    }
}

/**
 * Triggers a pre-filled prompt in the AI Assistant
 */
function sendQuickPrompt(text) {
    const input = document.getElementById("chat-input");
    input.value = text;
    document.getElementById("chat-form").dispatchEvent(new Event("submit"));
}

/**
 * Appends a message bubble to the chat interface
 */
function appendChatMessage(sender, text, isUser = false) {
    const chatWindow = document.getElementById("chat-window");
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${isUser ? "user-message" : "assistant-message"}`;

    const senderDiv = document.createElement("div");
    senderDiv.className = "message-sender";
    senderDiv.textContent = sender;

    const textDiv = document.createElement("div");
    textDiv.className = "message-text";
    textDiv.textContent = text;

    msgDiv.appendChild(senderDiv);
    msgDiv.appendChild(textDiv);
    chatWindow.appendChild(msgDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

/**
 * Handles Chat Form Submission to FastAPI / Groq
 */
async function handleChatSubmit(event) {
    event.preventDefault();
    const input = document.getElementById("chat-input");
    const submitBtn = document.getElementById("chat-submit-btn");
    const message = input.value.trim();

    if (!message) return;

    appendChatMessage("You", message, true);
    input.value = "";
    submitBtn.disabled = true;
    submitBtn.textContent = "Processing...";

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: message, session_id: SESSION_ID })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Failed to retrieve response from AI Assistant.");
        }

        appendChatMessage("Codenixia AI", data.reply, false);
    } catch (error) {
        appendChatMessage("System Notification", `Error: ${error.message}`, false);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Send Message";
    }
}

/**
 * Returns appropriate CSS class for priority badge
 */
function getPriorityBadgeClass(priority) {
    if (priority === "High") return "badge badge-high";
    if (priority === "Medium") return "badge badge-medium";
    return "badge badge-standard";
}

/**
 * Handles Lead Capture Form Submission & Displays Automated Workflow Output
 */
async function handleLeadSubmit(event) {
    event.preventDefault();
    const submitBtn = document.getElementById("lead-submit-btn");
    const resultBox = document.getElementById("automation-result-box");

    const payload = {
        full_name: document.getElementById("full_name").value.trim(),
        email: document.getElementById("email").value.trim(),
        phone: document.getElementById("phone").value.trim(),
        interest: document.getElementById("interest").value,
        message: document.getElementById("message").value.trim()
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Executing Automation Workflow...";
    resultBox.classList.add("hidden");

    try {
        const response = await fetch("/api/leads", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Failed to submit lead.");
        }

        // Display Automation Output
        const priorityEl = document.getElementById("result-priority");
        priorityEl.textContent = `Priority: ${data.lead.priority}`;
        priorityEl.className = getPriorityBadgeClass(data.lead.priority);

        document.getElementById("result-email").textContent = data.lead.automated_email;
        resultBox.classList.remove("hidden");

        document.getElementById("lead-form").reset();
    } catch (error) {
        alert(`Submission Error: ${error.message}`);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Submit & Run Automation";
    }
}

/**
 * Fetches and renders Admin Dashboard Data
 */
async function loadAdminDashboard() {
    try {
        const response = await fetch("/api/admin/dashboard");
        const data = await response.json();

        // Update KPI Metrics
        document.getElementById("metric-leads").textContent = data.metrics.total_leads;
        document.getElementById("metric-priority").textContent = data.metrics.high_priority_leads;
        document.getElementById("metric-automations").textContent = data.metrics.total_automations;
        document.getElementById("metric-chats").textContent = data.metrics.total_chats;

        cachedLeads = data.leads || [];
        renderLeadsTable(cachedLeads);
        renderLogsTable(data.automation_logs || []);
    } catch (error) {
        console.error("Failed to load dashboard data:", error);
    }
}

/**
 * Renders the Captured Leads Table
 */
function renderLeadsTable(leads) {
    const tbody = document.getElementById("leads-table-body");
    tbody.innerHTML = "";

    if (leads.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No leads recorded yet. Submit a lead from the Client Portal to test the workflow.</td></tr>`;
        return;
    }

    leads.forEach((lead, index) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><strong>${escapeHtml(lead.id)}</strong></td>
            <td>${escapeHtml(lead.timestamp)}</td>
            <td>${escapeHtml(lead.full_name)}</td>
            <td>${escapeHtml(lead.email)}<br><small style="color:#475569">${escapeHtml(lead.phone)}</small></td>
            <td>${escapeHtml(lead.interest)}</td>
            <td><span class="${getPriorityBadgeClass(lead.priority)}">${escapeHtml(lead.priority)}</span></td>
            <td>
                <button class="btn-secondary" onclick="openLeadModal(${index})">Inspect Response</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

/**
 * Renders the Automation Workflow Audit Logs Table
 */
function renderLogsTable(logs) {
    const tbody = document.getElementById("logs-table-body");
    tbody.innerHTML = "";

    if (logs.length === 0) {
        tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No workflow executions recorded yet.</td></tr>`;
        return;
    }

    logs.forEach(log => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><strong>${escapeHtml(log.id)}</strong></td>
            <td>${escapeHtml(log.timestamp)}</td>
            <td>${escapeHtml(log.workflow)}</td>
            <td>${escapeHtml(log.details)}</td>
            <td><span class="badge badge-medium">${escapeHtml(log.status)}</span></td>
        `;
        tbody.appendChild(tr);
    });
}

/**
 * Modal Controls for Inspecting Generated Emails
 */
function openLeadModal(index) {
    const lead = cachedLeads[index];
    if (!lead) return;

    document.getElementById("modal-recipient").textContent = `${lead.full_name} (${lead.email})`;
    document.getElementById("modal-interest").textContent = lead.interest;
    document.getElementById("modal-priority").textContent = lead.priority;
    document.getElementById("modal-email-body").textContent = lead.automated_email;

    document.getElementById("email-modal").classList.remove("hidden");
}

function closeModal() {
    document.getElementById("email-modal").classList.add("hidden");
}

/**
 * Utility to prevent XSS when rendering user inputs
 */
function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}