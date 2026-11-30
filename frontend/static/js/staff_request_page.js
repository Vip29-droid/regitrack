// ==========================================
// GET REQUEST ID FROM URL
// ==========================================

const urlParams = new URLSearchParams(window.location.search);
const requestId = urlParams.get('id');

if (requestId) {
    loadRequestDetails(requestId);
} else {
    console.error("No request ID provided.");
}
// =========================================================
// REGITRACK REQUEST PAGE
// JavaScript
// =========================================================


// =========================================================
// 1. ROUTING AND NAVIGATION
// Originally located inside the HTML <head>
// =========================================================

(function(){
    var currentRole = "registrar";

    var routes = {
        'main.html': '../Registrar/main.html',
        'requests.html': '../Registrar/requestList.html',
        'request-detail.html': '../Registrar/RequestPage.html',
        'scan.html': '../Registrar/Scan&Claim.html',
        'dashboard.html': '../Admin/analytics.html',
        'admin-users.html': '../Admin/User&Role.html',
        'admin-audit.html': '../Admin/Log.html',
        'admin-settings.html': '../Admin/Settings.html',
        'student-main.html': '../Extra/accounts.html',
        'accounts.html': '../Extra/accounts.html',
        'loginPage.html': '../Extra/loginPage.html'
    };

    window.RT = window.RT || {
        role: currentRole,

        setRole: function(v){
            this.role = v || null;

            try {
                sessionStorage.setItem('rt-role', v || '');
            } catch(e){}
        },

        go: function(target){
            var raw = String(target || '');
            var hash = '';
            var query = '';
            var i = raw.indexOf('#');

            if(i >= 0){
                hash = raw.slice(i);
                raw = raw.slice(0, i);
            }

            i = raw.indexOf('?');

            if(i >= 0){
                query = raw.slice(i);
                raw = raw.slice(0, i);
            }

            var name = raw.split('/').pop();
            var dest = routes[name] || name;

            if(dest.indexOf('../') === 0){
                location.href = dest + query + hash;
            } else {
                location.href = dest + query + hash;
            }
        }
    };

    if(!window.RT.role){
        window.RT.role = currentRole;
    }

    window.__RT_QS = '';
    window.__RT_HASH = location.hash || '';

    try {
        Object.defineProperty(window, '__nav', {
            configurable: true,

            set: function(v){
                window.RT.go(String(v));
            }
        });
    } catch(e){
        window.__nav = '';
    }

    document.addEventListener('click', function(e){
        var a = e.target.closest && e.target.closest('a[href]');

        if(!a) return;

        var hr = a.getAttribute('href');

        if(/^(main|requests|request-detail|scan|dashboard|admin-users|admin-audit|admin-settings|student-main)\.html([?#]|$)/.test(hr)){
            e.preventDefault();
            window.RT.go(hr);
        }
    }, true);

})();


// =========================================================
// 2. THEME INITIALIZATION
// =========================================================

(function(){
    try {
        var theme = localStorage.getItem('regitrack_theme');

        if(theme){
            document.documentElement.setAttribute('data-theme', theme);
        }
    } catch(e){}
})();




// =========================================================
// 6. STATUS BADGE
// =========================================================

function statusBadgeClass(st){

    if(st === 'Pending') return 'p2';

    if(st === 'In Review') return 'p3';

    if(st === 'Approved') return 'p4';

    if(st === 'Rejected') return 'pr';

    return 'p1';
}


// =========================================================
// 7. TOAST NOTIFICATION
// =========================================================

function toast(msg){

    const wrap = document.getElementById('ts');

    const el = document.createElement('div');

    el.className = 'toast';

    el.innerHTML = `
        <i>
            <svg class="i" viewBox="0 0 24 24">
                <polyline points="20 6 9 17 4 12"/>
            </svg>
        </i>
        <span>${msg}</span>
    `;

    wrap.appendChild(el);

    setTimeout(() => el.remove(), 3300);
}


// =========================================================
// 8. CONFETTI ANIMATION
// =========================================================

function burstConfetti(){

    const colors = [
        '#f5871f',
        '#14753f',
        '#0b4a2e',
        '#ffb066',
        '#d9edd3'
    ];

    for(let i = 0; i < 26; i++){

        const c = document.createElement('i');

        c.className = 'cf';

        c.style.background = colors[i % colors.length];

        c.style.setProperty(
            '--x',
            (Math.random() * 340 - 170) + 'px'
        );

        c.style.setProperty(
            '--y',
            (Math.random() * -180 - 40) + 'px'
        );

        c.style.setProperty(
            '--d',
            (Math.random() * 260 + 120) + 'px'
        );

        c.style.setProperty(
            '--r',
            (Math.random() * 540 - 270) + 'deg'
        );

        document.body.appendChild(c);

        setTimeout(() => c.remove(), 1450);
    }
}


// =========================================================
// 9. CARD POINTER EFFECT
// =========================================================

document.addEventListener('pointermove', e => {

    const target = e.target.closest('.card');

    if(!target) return;

    const r = target.getBoundingClientRect();

    target.style.setProperty(
        '--mx',
        (e.clientX - r.left) + 'px'
    );

    target.style.setProperty(
        '--my',
        (e.clientY - r.top) + 'px'
    );

}, { passive:true });


// =========================================================
// 10. BUTTON RIPPLE EFFECT
// =========================================================

document.addEventListener('click', e => {

    const btn = e.target.closest('.btn,.nv');

    if(!btn) return;

    const r = btn.getBoundingClientRect();

    const s = document.createElement('span');

    const d = Math.max(r.width, r.height) * 1.4;

    s.className = 'rpl';

    s.style.width = s.style.height = d + 'px';

    s.style.left =
        (e.clientX - r.left - d / 2) + 'px';

    s.style.top =
        (e.clientY - r.top - d / 2) + 'px';

    btn.appendChild(s);

    setTimeout(() => s.remove(), 620);
});


// =========================================================
// 11. SCROLL PROGRESS AND TOPBAR
// =========================================================

window.addEventListener('scroll', () => {

    const h =
        document.documentElement.scrollHeight -
        window.innerHeight;

    const pct = h > 0
        ? window.scrollY / h
        : 0;

    document.getElementById('v4p').style.transform =
        `scaleX(${pct})`;

    document.getElementById('topbar').classList.toggle(
        'sc',
        window.scrollY > 10
    );

}, { passive:true });


// =========================================================
// 12. THEME SWITCHING
// =========================================================

const savedTheme =
    localStorage.getItem('regitrack_theme');

if(savedTheme){
    document.documentElement.setAttribute(
        'data-theme',
        savedTheme
    );
}

function toggleTheme(){

    const root = document.documentElement;

    const isDark =
        root.getAttribute('data-theme') === 'dark' ||
        (
            !root.getAttribute('data-theme') &&
            window.matchMedia('(prefers-color-scheme: dark)').matches
        );

    const next = isDark ? 'light' : 'dark';

    root.setAttribute('data-theme', next);

    localStorage.setItem('regitrack_theme', next);

    toast(`Switched to ${next} mode`);
}


// =========================================================
// 13. PROFILE AND NOTIFICATION POPOVERS
// =========================================================

function togglePop(id, ev){

    ev.stopPropagation();

    const el = document.getElementById(id);

    const wasOn = el.classList.contains('on');

    closePops();

    if(!wasOn){
        el.classList.add('on');
    }
}

function closePops(){

    document.querySelectorAll('.pop').forEach(p => {
        p.classList.remove('on');
    });
}

document.addEventListener('click', e => {

    if(
        !e.target.closest('.pw') &&
        !e.target.closest('#globalSearchWrap')
    ){
        closePops();
    }
});









// =========================================================
// 20. APPROVE, REJECT OR MARK IN REVIEW
// =========================================================


async function decideRequest(newStatus, rejectionRemarks = '') {
    const reqId = selectedReqId;
    const note = rejectionRemarks.trim() || '';
    let nstatus = '';

    if (!reqId) {
        toast('No request selected.');
        return;
    }
    if(newStatus === 'Approved')  nstatus = 'Ready for Pickup' 
    else nstatus = newStatus

    // Require remarks for rejection
    if (nstatus === 'Rejected' && !note) {
        toast('Please enter a reason in Registrar Remarks before rejecting.');

        if (remarksInput) {
            remarksInput.focus();
        }

        return;
    }

    

    // Prevent duplicate actions
    const buttons = document.querySelectorAll(
        '#pendingTab button'
    );

    buttons.forEach(button => button.disabled = true);

    try {
        const response = await fetch(
            `/registrar/api/requests/${encodeURIComponent(reqId)}/decision`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin',
                body: JSON.stringify({
                    status: nstatus,
                    remarks: note
                })
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || 'Failed to update request.');
        }

        // Close modal only after successful submission
        if (newStatus === 'Rejected') {
            closeModal();
        }

        // Refresh request details using the database response
        if (data.request) {
            renderRequestDetail(data.request);
        } else {
            await loadRequestDetails(reqId);
        }

        // Hide approval decision panel after successful decision
        const pendingTab = document.getElementById('pendingTab');
        if (pendingTab) {
            pendingTab.style.display = 'none';
        }

        if (newStatus === 'Approved') {
            burstConfetti();
            toast(`${reqId} successfully approved!`);
        } else {
            toast(`${reqId} successfully rejected.`);
        }
        
    } catch (error) {
        console.error('Decision update error:', error);
        toast(error.message || 'Unable to update request.');
    } finally {
        buttons.forEach(button => button.disabled = false);
    }
}



// =========================================================
// 21. PREVIOUS AND NEXT REQUEST
// =========================================================

function cycleDetailRequest(dir){

    const idx = REQUESTS.findIndex(
        r => r.id === selectedReqId
    );

    const nextIdx =
        (idx + dir + REQUESTS.length) %
        REQUESTS.length;

    selectRequest(REQUESTS[nextIdx].id);
}


// =========================================================
// 22. DOCUMENT PREVIEW MODAL
// =========================================================

function previewAttachment(fileName, studentName){

    const bg = document.getElementById('modalBg');

    document.getElementById('modalContent').innerHTML = `

        <div class="sec">

            <h2>Document Preview</h2>

            <button class="ib"
                style="width:36px;height:36px"
                onclick="closeModal()">
                ✕
            </button>

        </div>

        <div style="padding:24px;border-radius:18px;background:var(--mint2);border:1.5px dashed var(--g7);text-align:center;margin-bottom:16px">

            <div class="ic g"
                style="margin:0 auto 12px;width:52px;height:52px">

                <svg class="i"
                    style="width:24px;height:24px"
                    viewBox="0 0 24 24">

                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>

                    <polyline points="14 2 14 8 20 8"/>

                </svg>

            </div>

            <b style="display:block;font-size:15px;margin-bottom:4px">
                ${fileName}
            </b>

            <span class="mu">
                Uploaded by ${studentName} • Digital Signature & Checksum Valid
            </span>

        </div>

        <button class="btn w" onclick="closeModal()">
            Done Reviewing
        </button>

    `;

    bg.classList.add('on');
}


// =========================================================
// 23. CLOSE MODAL
// =========================================================

function closeModal(){

    document.getElementById('modalBg')
        .classList.remove('on');
}


// =========================================================
// 24. LOGOUT
// =========================================================

function logoutAdmin(){

    closePops();

    localStorage.removeItem(
        'regitrack_selected_req'
    );

    window.__nav = 'student-main.html#login';
}


// =========================================================
// 25. EXPORT REQUESTS TO CSV
// =========================================================

function exportCSV(){

    const headers = [
        'Request ID',
        'Student Name',
        'Student No',
        'Type',
        'Date',
        'Fee',
        'Status'
    ];

    const rows = REQUESTS.map(r => [

        r.id,

        `"${r.studentName}"`,

        r.studentNo,

        `"${r.type}"`,

        r.date,

        r.fee,

        r.status

    ].join(','));

    const blob = new Blob(
        [[headers.join(','), ...rows].join('\n')],
        {type:'text/csv'}
    );

    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');

    a.href = url;

    a.download = 'regitrack_requests_export.csv';

    a.click();

    URL.revokeObjectURL(url);

    toast('Exported requests to CSV');
}


// =========================================================
// 26. UPDATE PROCESSING STATUS AND QR INDICATOR
// =========================================================

function stApply(){

    const v =
        document.getElementById('stSel').value;

    const mail =
        document.getElementById('stMail').checked;

    const q =
        document.getElementById('stQr');


    if(v === 'Ready for Pickup'){

        q.textContent = 'QR pass: Active';

        q.className = 'pill p4';

    } else if(v === 'Released'){

        q.textContent = 'QR pass: Redeemed';

        q.className = 'pill p5';

    } else if(v === 'Rejected'){

        q.textContent = 'QR pass: Not issued';

        q.className = 'pill pr';

    } else {

        q.textContent = 'QR pass: Not issued';

        q.className = 'pill p1';
    }

    toast(
        'Status set to ' +
        v +
        (mail ? ' · email sent to student' : '')
    );
}


// =========================================================
// 27. INITIALIZE PAGE
// =========================================================

window.addEventListener('DOMContentLoaded', () => {
    loadHeaderProfile();

    if (selectedReqId) {
        loadRequestDetails(selectedReqId);
    } else {
        const name = document.getElementById('detName');

        if (name) {
            name.textContent = 'No request selected';
        }
    }
});


// =========================================================
// 28. LAYOUT V5 SIDEBAR AND DATE/TIME
// Originally located in layout-v5-js
// =========================================================

(function(){

    function titles(){

        document.querySelectorAll('.side .nv')
            .forEach(function(n){

                if(!n.title){

                    n.title = n.textContent
                        .replace(/\s+/g, ' ')
                        .trim()
                        .replace(/\d+$/, '')
                        .trim();
                }

            });
    }

    titles();

    document.addEventListener(
        'DOMContentLoaded',
        titles
    );


    // Keep active navigation item visible on mobile

    var on = document.querySelector('.side .nv.on');

    if(
        on &&
        on.scrollIntoView &&
        innerWidth <= 760
    ){

        try {

            on.scrollIntoView({
                inline:'center',
                block:'nearest'
            });

        } catch(e){}
    }


    // DATE AND TIME DISPLAY

    function updateClock(){

        var d = new Date();

        var e = document.getElementById('clk');

        if(e){

            e.textContent =
                d.toLocaleDateString('en-US', {
                    weekday:'short',
                    month:'short',
                    day:'numeric'
                }) +
                ' · ' +
                d.toLocaleTimeString('en-US', {
                    hour:'numeric',
                    minute:'2-digit'
                });
        }
    }

    updateClock();

    setInterval(updateClock, 15000);

})();


// =========================================================
// LOGOUT
// =========================================================
async function logoutStaff() {
    try {
        // Check whether the current session is authenticated
        const authCheck = await fetch("/auth/me", {
            method: "GET",
            credentials: "same-origin"
        });

        if (!authCheck.ok) {
            console.error("Session check failed:", authCheck.status);
            alert("Your session has expired. Please log in again.");
            window.location.href = "/";
            return;
        }

        // Send logout request
        const response = await fetch("/auth/logout", {
            method: "POST",
            credentials: "same-origin"
        });

        const data = await response.json();

        if (response.ok && data.success) {
            window.location.href = "/";
        } else {
            console.error("Logout failed:", response.status, data);
            alert("Unable to log out. Please try again.");
        }

    } catch (error) {
        console.error("Logout error:", error);
        alert("An error occurred while logging out.");
    }
}


// ==========================================
// DATABASE-BASED REQUEST DETAILS
// ==========================================

let selectedReqId = new URLSearchParams(
    window.location.search
).get('id');

let CURRENT_REQUEST = null;

if (!selectedReqId) {
    console.error("No request ID provided.");
}




function escapeHTML(value) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    };

    return String(value ?? '').replace(/[&<>"']/g, char => map[char]);
}


// ==========================================
// FORMAT DATE
// ==========================================

function formatRequestDateTime(value) {
    if (!value) return 'Not available';

    const date = new Date(String(value).replace(' ', 'T'));

    if (isNaN(date.getTime())) {
        return String(value);
    }

    return date.toLocaleString('en-PH', {
        dateStyle: 'medium',
        timeStyle: 'short'
    });
}


// ==========================================
// STATUS DISPLAY
// ==========================================

function displayRequestStatus(status) {
    if (['Submitted', 'Processing'].includes(status)) {
        return 'Pending';
    }

    if (['Ready for Pickup', 'Released'].includes(status)) {
        return 'Approved';
    }

    if (status === 'Under Review') {
        return 'Under Review';
    }

    return status || 'Unknown';
}


// ==========================================
// STATUS BADGE
// ==========================================

function statusBadgeClass(status) {
    if (['Submitted', 'Processing'].includes(status)) {
        return 'p2';
    }

    if (status === 'Under Review' || status === 'On Hold') {
        return 'p3';
    }

    if (['Ready for Pickup', 'Released'].includes(status)) {
        return 'p4';
    }

    if (status === 'Rejected') {
        return 'pr';
    }

    return 'p1';
}


// ==========================================
// INITIALS
// ==========================================

function getInitials(name) {
    return String(name || '')
        .trim()
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map(part => part[0])
        .join('')
        .toUpperCase() || 'NA';
}


// ==========================================
// WORKFLOW STEPPER
// ==========================================

function renderRequestStepper(status) {

    const stepper = document.getElementById('detStepper');

    if (!stepper) return;

    const steps = [
        'Submitted',
        'Document Check',
        'Registrar Approval',
        'Ready / Released'
    ];

    let stepIndex = 0;

    if (['Under Review', 'Processing', 'On Hold'].includes(status)) {
        stepIndex = 1;
    } else if (status === 'Ready for Pickup') {
        stepIndex = 3;
    } else if (status === 'Released') {
        stepIndex = 3;
    } else if (status === 'Rejected') {
        stepIndex = -1;
    }

    stepper.innerHTML = steps.map((label, idx) => {

        let cls = '';
        let icon = idx + 1;

        if (status === 'Rejected') {

            cls = idx <= 1 ? 'rj' : '';

            if (idx === 1) {
                icon = '✕';
            }

        } else if (status === 'Released') {

            cls = 'd';

            icon = `
                <svg class="i" viewBox="0 0 24 24">
                    <polyline points="20 6 9 17 4 12"/>
                </svg>
            `;

        } else if (idx < stepIndex) {

            cls = 'd';

            icon = `
                <svg class="i" viewBox="0 0 24 24">
                    <polyline points="20 6 9 17 4 12"/>
                </svg>
            `;

        } else if (idx === stepIndex) {

            cls = 'c';
        }

        return `
            <div class="sp1 ${cls}">
                <b>${icon}</b>
                <span>${escapeHTML(label)}</span>
            </div>
        `;

    }).join('');
}


// ==========================================
// RENDER DATABASE REQUEST
// ==========================================

function renderRequestDetail(req) {

    if (!req) return;

    CURRENT_REQUEST = req;

    const status = req.status || 'Unknown';
    const displayStatus = displayRequestStatus(status);

    // REQUEST IDENTIFICATION

    const idElement = document.getElementById('detId');

    if (idElement) {
        idElement.textContent = req.reference_number || req.request_id;
    }

    const pill = document.getElementById('detStatusPill');

    if (pill) {
        pill.textContent = displayStatus;
        pill.className = `pill ${statusBadgeClass(status)}`;
    }

    const subtitle = document.getElementById('detSubtitle');

    if (subtitle) {
        subtitle.textContent =
            `Submitted on ${formatRequestDateTime(req.submitted_at)} • ${req.document_name || 'Document Request'}`;
    }

    // WORKFLOW

    renderRequestStepper(status);

    // APPLICANT INFORMATION

    const payPill = document.getElementById('detFee');

    if (payPill) {
        payPill.textContent =
            `₱${Number(req.total_fee || 0).toLocaleString('en-PH', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            })}`;
    }

    const avatar = document.getElementById('detAvatar');

    if (avatar) {
        avatar.textContent = getInitials(req.student_name);
    }

    const name = document.getElementById('detName');

    if (name) {
        name.textContent = req.student_name || 'Unknown Student';
    }

    const studentMeta = document.getElementById('detStudentMeta');

    if (studentMeta) {
        studentMeta.textContent = req.student_number || 'No student number';
    }

    const type = document.getElementById('detType');

    if (type) {
        type.textContent = req.document_name || 'Unknown Document';
    }

    const date = document.getElementById('detDate');

    if (date) {
        date.textContent = formatRequestDateTime(req.submitted_at);
    }

    const purpose = document.getElementById('detPurpose');

    if (purpose) {
        purpose.textContent = req.purpose ??'Not available';
    }

    const copies = document.getElementById('detCopies');

    if (copies) {
        copies.textContent = req.quantity ?? 'Not available';
    }


    const email = document.getElementById('detEmail');

    if (email) {
        email.textContent = req.student_email || 'No email available';
    }


    const pickup = document.getElementById('detReady');

    if (pickup) {
        pickup.textContent = formatRequestDateTime(req.ready_at) ?? 'Not yet scheduled';
    }

    const reason = document.getElementById('detReason');
    const reasonRow = document.getElementById('reasonRow');

    if (reason) {
        if (req.status && req.status == "Rejected") {
            reason.textContent = formatRequestDateTime(req.remarks);
            reasonRow.style.display = ''; 
        }
    }

    const release = document.getElementById('detRelease');
    const releaseRow = document.getElementById('releaseRow');

    if (release) {
        if (req.released_at && req.released_at !== "NULL") {
            release.textContent = formatRequestDateTime(req.released_at);
            releaseRow.style.display = ''; 
        }
    }

    const qr = document.getElementById('detQr');
    const qrRow = document.getElementById('qrRow');

    if (qr) {
        if (req.used_at && req.used_at !== "NULL") {
            qr.textContent = formatRequestDateTime(req.used_at);
            qrRow.style.display = ''; 
        }
    }

    const remarks = document.getElementById('adminRemarksInput');

    if (remarks) {
        remarks.value = '';
    }


    const pendingTab = document.getElementById('pendingTab');

    if(pendingTab) {
         if(req.status == "Submitted" || req.status == "Processing") {
            pendingTab.style.display = '';
        }
    }
   
    const requestInfo = document.getElementById('requestInfo');
    if(requestInfo) {
        if(req.status == "Rejected" || req.status == "Released" 
            || (req.status == "Ready for Pickup" && req.used_at == null)) {
            requestInfo.classList.replace('c7', 'c12');
        }
    }
    
    // REQUIREMENTS & RELEASE TAB
    const releaseTab = document.getElementById('releaseTab');

    if (releaseTab) {
        releaseTab.style.display =
            req.status === "Ready for Pickup" && req.used_at !== null
                ? ''
                : 'none';
    }

    updatePendingBadge();
    renderRequirements(req.requirements);
}


// ==========================================
// LOAD REQUEST FROM DATABASE
// ==========================================

async function loadRequestDetails(requestId) {

    if (!requestId) {
        console.error("Missing request ID.");
        return;
    }

    // Automatically change Submitted to Processing
    await markRequestAsProcessing(requestId);

    const nameElement = document.getElementById('detName');

    if (nameElement) {
        nameElement.textContent = 'Loading request...';
    }

    try {

        const response = await fetch(
            `/registrar/api/requests/${encodeURIComponent(requestId)}`,
            {
                method: 'GET',
                credentials: 'same-origin'
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(
                data.message || 'Unable to retrieve request.'
            );
        }

        renderRequestDetail(data.request);

    } catch (error) {

        console.error('Request detail loading error:', error);

        const name = document.getElementById('detName');

        if (name) {
            name.textContent = 'Unable to load request';
        }

        const timeline = document.getElementById('detTimeline');

        if (timeline) {
            timeline.innerHTML = `
                <div class="empty">
                    <p class="mu">
                        Unable to retrieve request details from the database.
                    </p>
                </div>
            `;
        }
    }
}




function openRejectModal() {
    const modalContent = document.getElementById('modalContent');
    const modalBg = document.getElementById('modalBg');

    modalContent.innerHTML = `
        <div class="sec">
            <h2>Reject Request</h2>

            <button
                class="ib"
                type="button"
                style="width:36px;height:36px"
                onclick="closeModal()"
            >✕</button>
        </div>

        <p class="mu" style="margin-bottom:16px">
            Please provide a reason for rejecting this document request.
            The remarks will be recorded for the applicant.
        </p>

        <form id="rejectRequestForm" style="display:grid;gap:12px">

            <div>
                <label
                    for="rejectRemarks"
                    style="display:block;font-size:13px;font-weight:700;margin-bottom:6px"
                >
                    Registrar Remarks (Reason for rejection)
                </label>

                <textarea
                    id="rejectRemarks"
                    class="ta"
                    placeholder="Explain why this request is being rejected..."
                    required
                    maxlength="1000"
                    style="width:100%"
                ></textarea>
            </div>

            <div style="display:flex;gap:10px;margin-top:8px">
                <button
                    class="btn ol w"
                    type="button"
                    onclick="closeModal()"
                >Cancel</button>

                <button
                    class="btn dn-btn w"
                    type="submit"
                >Reject Request</button>
            </div>
        </form>
    `;

    modalBg.classList.add('on');

    document.getElementById('rejectRequestForm')
        .addEventListener('submit', async function(e) {
            e.preventDefault();

            const remarks = document
                .getElementById('rejectRemarks')
                .value.trim();

            if (!remarks) {
                toast('Please provide a reason for rejection.');
                doumecnt.getElementById('rejectRemarks').focus();
                return;
            }

            // Pass the remarks to the rejection function
            await decideRequest('Rejected', remarks);
        });
}


async function updatePendingBadge() {
    const badge = document.getElementById('navPendingBadge');

    if (!badge) return;

    try {
        const response = await fetch('/registrar/api/requests/pending-count');
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message);
        }

        const count = Number(data.count) || 0;

        badge.textContent = count;

        // Hide badge if there are no pending requests
        badge.style.display = count > 0 ? '' : 'none';

    } catch (error) {
        console.error('Unable to update pending badge:', error);
    }
}

async function loadHeaderProfile() {
    try {
        const response = await fetch('/auth/me', {
            credentials: 'same-origin'
        });

        if (!response.ok) {
            throw new Error('Failed to load staff profile');
        }

        const data = await response.json();

        if (!data.success || !data.user) {
            throw new Error('Staff account data unavailable');
        }

        const user = data.user;
        const fullName = user.full_name || 'Registrar Staff';
        const email = user.email || 'No email available';

        const initials = fullName
            .split(/\s+/)
            .filter(Boolean)
            .map(name => name[0])
            .join('')
            .toUpperCase();

        // Header profile
        const avatar = document.getElementById('ab');
        if (avatar) avatar.textContent = initials;

        // Profile popup
        const profileName = document.getElementById('profileName');
        const profileEmail = document.getElementById('profileEmail');

        if (profileName) profileName.textContent = fullName;
        if (profileEmail) profileEmail.textContent = email;

    } catch (error) {
        console.error('Error loading staff header profile:', error);
    }
}


// ==========================================
// RENDER DATABASE REQUIREMENTS
// ==========================================

function renderRequirements(requirements) {
    const container = document.getElementById('requirementsChecklist');

    if (!container) return;

    if (!requirements || requirements.length === 0) {
        container.innerHTML = `
            <p class="mu">No requirements configured for this document.</p>
        `;
        return;
    }

    container.innerHTML = requirements.map(req => `
        <label style="display:flex;gap:10px;align-items:flex-start">
            <input
                type="checkbox"
                class="requirement-check"
                data-requirement-id="${req.requirement_id}"
                data-required="${Number(req.is_required)}"
                style="margin-top:4px"
            >

            <span>
                ${req.requirement_text}
                ${Number(req.is_required) === 1
                    ? '<span style="color:var(--danger);font-size:12px">Required</span>'
                    : '<span class="mu" style="font-size:12px">Optional</span>'
                }
            </span>
        </label>
    `).join('');
}

function validateReleaseChecklist() {

    const requirements = document.querySelectorAll('.requirement-check');

    const missingRequirements = Array.from(requirements).filter(check => {
        return Number(check.dataset.required) === 1 && !check.checked;
    });

    const paymentVerified = document.getElementById('paymentVerified');
    const feeVerified = document.getElementById('feeVerified');

    if (missingRequirements.length > 0) {
        toast('Please verify all required document requirements.');
        return false;
    }

    if (paymentVerified && !paymentVerified.checked) {
        toast('Please verify the payment receipt.');
        return false;
    }

    if (feeVerified && !feeVerified.checked) {
        toast('Please confirm the required fee.');
        return false;
    }

    return true;
}

function showPrintingAnimation() {
    const modalBg = document.getElementById('modalBg');
    const modalContent = document.getElementById('modalContent');

    modalContent.innerHTML = `
        <div style="text-align:center;padding:30px 20px">
            <div class="printing-animation">
                <svg viewBox="0 0 24 24" width="60" height="60" fill="none"
                    stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <rect x="6" y="2" width="12" height="8" rx="1"/>
                    <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>
                    <path d="M6 14h12v8H6z"/>
                    <path d="M17 12h1"/>
                </svg>
            </div>

            <h2 style="margin-top:20px">Preparing Document</h2>

            <p class="mu" id="printingMessage">
                Finalizing request release...
            </p>

            <div style="margin-top:20px;height:6px;background:var(--border);border-radius:10px;overflow:hidden">
                <div id="printingProgress"
                    style="height:100%;width:0%;background:var(--g7);transition:width 2s ease">
                </div>
            </div>
        </div>
    `;

    modalBg.classList.add('on');

    requestAnimationFrame(() => {
        const progress = document.getElementById('printingProgress');
        if (progress) progress.style.width = '100%';
    });
}

async function releaseRequest() {

    // 1. Validate checklist
    if (!validateReleaseChecklist()) return;

    if (!selectedReqId) {
        toast('No request selected.');
        return;
    }

    // 2. Collect checked requirement IDs
    const checkedRequirements = Array.from(
        document.querySelectorAll('.requirement-check:checked')
    ).map(check => Number(check.dataset.requirementId));

    // 3. Collect checklist verification
    const paymentVerified =
        document.getElementById('paymentVerified')?.checked || false;

    const feeVerified =
        document.getElementById('feeVerified')?.checked || false;

    // 4. Show simulated printing animation
    showPrintingAnimation();

    try {
        const response = await fetch(
            `/registrar/api/requests/${encodeURIComponent(selectedReqId)}/release`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin',
                body: JSON.stringify({
                    checked_requirements: checkedRequirements,
                    payment_verified: paymentVerified,
                    fee_verified: feeVerified
                })
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || 'Failed to release request.');
        }

        // 5. Display completion
        const modalContent = document.getElementById('modalContent');

        modalContent.innerHTML = `
            <div style="text-align:center;padding:30px 20px">
                <div style="font-size:48px;margin-bottom:12px">✓</div>

                <h2>Document Released</h2>

                <p class="mu" style="margin-top:10px">
                    The request has been successfully finalized and recorded.
                </p>

                <button class="btn w" style="margin-top:20px"
                    onclick="closeModal()">
                    Done
                </button>
            </div>
        `;

        // 6. Reload request details
        await loadRequestDetails(selectedReqId);

        // 7. Update navigation badge
        updatePendingBadge();

    } catch (error) {
        console.error('Release error:', error);

        const modalContent = document.getElementById('modalContent');

        modalContent.innerHTML = `
            <div style="padding:24px;text-align:center">
                <h2>Release Failed</h2>

                <p class="mu" style="margin:12px 0">
                    ${error.message || 'Unable to release request.'}
                </p>

                <button class="btn ol w" onclick="closeModal()">
                    Close
                </button>
            </div>
        `;
    }
}

async function markRequestAsProcessing(requestId) {
    try {
        const response = await fetch(
            `/registrar/api/requests/${requestId}/start-review`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            console.error(data.message);
            return false;
        }

        return true;

    } catch (error) {
        console.error('Unable to start request review:', error);
        return false;
    }
}
