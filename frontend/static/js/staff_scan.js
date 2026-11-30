/* ================= ROUTING ================= */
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

      location.href = dest + query + hash;
    }
  };

  if(!window.RT.role) window.RT.role = currentRole;

  window.__RT_QS = '';
  window.__RT_HASH = location.hash || '';

  try {
    Object.defineProperty(window, '__nav', {
      configurable: true,
      set: function(v){
        window.RT.go(String(v));
      }
    });
  } catch(e) {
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

/* ================= THEME INITIALIZATION ================= */
try {
  var __t = localStorage.getItem('regitrack_theme');
  if(__t) document.documentElement.setAttribute('data-theme', __t);
} catch(e){}


let REQUESTS = JSON.parse(localStorage.getItem('regitrack_requests') || 'null') || [];


let LOG = [];

let stats = {ver:0, rej:0};
let cur = null;
let stream = null;


/* ================= TOAST ================= */

function toast(msg){
  const w = document.getElementById('ts');
  const el = document.createElement('div');

  el.className = 'toast';

  el.innerHTML =
    '<i><svg class="i" viewBox="0 0 24 24">' +
    '<polyline points="20 6 9 17 4 12"/>' +
    '</svg></i><span>' + msg + '</span>';

  w.appendChild(el);

  setTimeout(() => el.remove(), 3300);
}


/* ================= ESCAPE HTML ================= */

function esc(s){
  return String(s).replace(/[&<>"]/g, c => ({
    '&':'&amp;',
    '<':'&lt;',
    '>':'&gt;',
    '"':'&quot;'
  }[c]));
}


async function loadClaimLogs() {
    const logBody = document.getElementById('logBody');

    logBody.innerHTML = `
        <tr>
            <td colspan="6">Loading claim records...</td>
        </tr>
    `;

    try {
        const response = await fetch('/registrar/api/claim-logs', {
            method: 'GET',
            credentials: 'same-origin'
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || 'Unable to load claim records.');
        }

        LOG = Array.isArray(result.logs) ? result.logs : [];

        renderLog();

    } catch (error) {
        console.error('Claim logs error:', error);

        logBody.innerHTML = `
            <tr>
                <td colspan="6">Unable to load claim records.</td>
            </tr>
        `;
    }
}



/* ================= RENDER CLAIM LOG ================= */


function renderLog() {
    const logBody = document.getElementById('logBody');

    logBody.innerHTML = LOG.map(l =>
        '<tr style="cursor:default">' +
            '<td>' + esc(formatClaimDate(l.used_at)) + '</td>' +
            '<td><b style="color:var(--g7)">' + esc(l.reference_number) + '</b></td>' +
            '<td><b>' + esc(l.student_name) + '</b></td>' +
            '<td>' + esc(l.document_name) + '</td>' +
            '<td><span class="pill p5">Redeemed</span></td>' +
        '</tr>'
    ).join('');

    if (LOG.length === 0) {
        logBody.innerHTML = `
            <tr>
                <td colspan="5">No redeemed QR records found.</td>
            </tr>
        `;
    }

    document.getElementById('logCount').textContent =
        LOG.length + ' entr' + (LOG.length === 1 ? 'y' : 'ies');

}


/* ================= VERIFY QR / REFERENCE CODE ================= */

let scannedRequestId = null;

async function verify(raw) {

    const code = String(raw || '').trim().toUpperCase();
    const res = document.getElementById('res');

    if (!code) {
        toast('Scan or enter a request reference code.');
        isProcessingQR = false;
        return;
    }

    scannedRequestId = null;

    res.className = 'res';
    res.innerHTML = '<p>Retrieving request information...</p>';

    try {

        const response = await fetch('/registrar/api/scan-request', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                reference_number: code
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {

            res.className = 'res bad';

            res.innerHTML = `
                <h3>Request not found</h3>
                <p>No request matches reference code
                <b>${esc(code)}</b>.</p>
            `;

            toast(data.message || 'Invalid request reference code.');
            return;
        }

        scannedRequestId = data.request_id;

        // Determine whether the request was already redeemed
        const isRedeemed = data.status === 'Released';

        res.className = isRedeemed ? 'res used' : 'res ok';

        res.innerHTML = `
            <h3>
                ${isRedeemed
                    ? `<svg class="i" viewBox="0 0 24 24" style="color:#b3600a">
                        <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>
                        <line x1="12" y1="9" x2="12" y2="13"/>
                        <line x1="12" y1="17" x2="12.01" y2="17"/>
                       </svg>
                       Already Redeemed`
                    : `<svg class="i" viewBox="0 0 24 24" style="color:#12703a">
                        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                        <polyline points="22 4 12 14.01 9 11.01"/>
                       </svg>
                       Request Found`
                }
            </h3>

            <div class="kv">
                <span>Student</span>
                <b>${esc(data.student_name)}</b>
            </div>

            <div class="kv">
                <span>Student no.</span>
                <b>${esc(data.student_number)}</b>
            </div>

            <div class="kv">
                <span>Document</span>
                <b>${esc(data.document_name)}</b>
            </div>

            <div class="kv">
                <span>Reference code</span>
                <b>${esc(data.reference_number)}</b>
            </div>

            <div class="kv">
                <span>Request status</span>
                <b>${esc(data.status)}</b>
            </div>

            ${data.status === 'Ready for Pickup' ? `
                <button class="btn w" style="margin-top:14px"
                    onclick="redeemScannedRequest()">
                    <svg class="i" viewBox="0 0 24 24">
                        <polyline points="20 6 9 17 4 12"/>
                    </svg>
                    <span>Redeem Request</span>
                </button>
            ` : data.status === 'Released' ? `
                <button class="btn w" style="margin-top:14px"
                    onclick="viewScannedRequest()">
                    <svg class="i" viewBox="0 0 24 24">
                        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8S1 12 1 12z"/>
                        <circle cx="12" cy="12" r="3"/>
                    </svg>
                    <span>View Request Details</span>
                </button>
            ` : data.status === 'Rejected' ? `
                <div class="notice rejected" style="margin-top:14px">
                    <p>
                        <b>Request Rejected</b><br>
                        This request has been rejected by the Registrar.
                        Please check the request details for the rejection reason.
                    </p>
                </div>
            ` : `
                <div class="notice pending" style="margin-top:14px">
                    <p>
                        <b>Request Still Pending</b><br>
                        This request is currently ${esc(data.status)}.
                        Please wait until it is approved and marked as Ready for Pickup.
                    </p>
                </div>
            `}
        `;

        toast(
            isRedeemed
                ? 'This request has already been redeemed.'
                : 'Request successfully retrieved.'
        );

    } catch (error) {

        console.error('QR verification error:', error);

        res.className = 'res bad';

        res.innerHTML = `
            <h3>Verification Failed</h3>
            <p>Unable to retrieve request information. Please try again.</p>
        `;

        toast('Unable to verify request.');

    } finally {
        isProcessingQR = false;
    }
}

/* ================= REDEEM SCANNED REQUEST ================= */

async function redeemScannedRequest() {

    if (!scannedRequestId) {
        toast('No request has been retrieved.');
        return;
    }

    try {

        const response = await fetch(
            `/registrar/api/requests/${scannedRequestId}/redeem-qr`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            toast(data.message || 'Unable to redeem QR code.');
            return;
        }

        toast('QR code successfully redeemed.');

        // Open the request detail page after successful redemption
        openRequestPage(scannedRequestId);

    } catch (error) {

        console.error('Redeem QR Error:', error);
        toast('Unable to connect to the server.');

    }
}

/* ================= VIEW SCANNED REQUEST ================= */

function viewScannedRequest() {

    if (!scannedRequestId) {
        toast('No request has been retrieved.');
        return;
    }

    openRequestPage(scannedRequestId);
}



/* ================= QR CAMERA SCANNER ================= */

let qrScanner = null;
let cameraRunning = false;
let isProcessingQR = false;

async function toggleCam() {
    const btnText = document.querySelector('#camBtn span');
    const camState = document.getElementById('camState');

    // STOP CAMERA
    if (cameraRunning) {
        await stopCamera();
        return;
    }

    try {
        qrScanner = new Html5Qrcode("qr-reader");

        const useRearCamera =
            document.getElementById('camSel').selectedIndex === 1;

        const cameraConfig = useRearCamera
            ? { facingMode: "environment" }
            : { facingMode: "user" };

        document.getElementById('qr-reader').hidden = false;
        
        await qrScanner.start(
            cameraConfig,
            {
                fps: 10,
                qrbox: {
                    width: 250,
                    height: 250
                }
            },
            async (decodedText) => {

                if (isProcessingQR) return;

                isProcessingQR = true;

                // Stop scanning after detecting a QR code
                await stopCamera();

                // Verify the scanned reference code
                await verify(decodedText);
            },
            () => {
                // Ignore continuous scanning errors.
            }
        );

        cameraRunning = true;

        document.getElementById('camPh').hidden = true;
        document.getElementById('camFr').hidden = false;
        document.getElementById('camLn').hidden = false;

        btnText.textContent = 'Stop camera';

        camState.textContent = 'Scanning…';
        camState.className = 'pill p4';

    } catch (error) {
        console.error('Camera error:', error);

        toast('Unable to access camera. Check your camera permission.');

        camState.textContent = 'Camera unavailable';
        camState.className = 'pill pr';

        qrScanner = null;
        cameraRunning = false;
    }
}


/* ================= STOP CAMERA ================= */

async function stopCamera() {

    if (qrScanner && cameraRunning) {
        try {
            document.getElementById('qr-reader').hidden = true;
            await qrScanner.stop();
            await qrScanner.clear();
        } catch (error) {
            console.error('Scanner stop error:', error);
        }
    }

    qrScanner = null;
    cameraRunning = false;

    document.getElementById('camPh').hidden = false;
    document.getElementById('camFr').hidden = true;
    document.getElementById('camLn').hidden = true;

    document.querySelector('#camBtn span').textContent = 'Start camera';

    const camState = document.getElementById('camState');
    camState.textContent = 'Camera off';
    camState.className = 'pill p1';
}


/* ================= EXPORT CLAIM LOG ================= */

function exportClaims(){
  const rows = LOG.map(l =>
    [
      l.t,
      l.req,
      '"' + l.name + '"',
      '"' + l.doc + '"',
      l.code,
      'Redeemed'
    ].join(',')
  );

  const blob = new Blob([
    ['Time,Request ID,Student,Document,Pass code,QR status']
      .concat(rows)
      .join('\n')
  ], {
    type:'text/csv'
  });

  const a = document.createElement('a');

  a.href = URL.createObjectURL(blob);
  a.download = 'regitrack_claim_log.csv';
  a.click();

  toast('Exported claim log');
}


/* ================= THEME ================= */

const savedTheme = localStorage.getItem('regitrack_theme');

if(savedTheme){
  document.documentElement.setAttribute('data-theme', savedTheme);
}

function toggleTheme(){
  const r = document.documentElement;

  const d =
    r.getAttribute('data-theme') === 'dark' ||
    (!r.getAttribute('data-theme') &&
    matchMedia('(prefers-color-scheme: dark)').matches);

  const n = d ? 'light' : 'dark';

  r.setAttribute('data-theme', n);
  localStorage.setItem('regitrack_theme', n);

  toast('Switched to ' + n + ' mode');
}


/* ================= POPOVERS ================= */

function togglePop(id, ev){
  ev.stopPropagation();

  const el = document.getElementById(id);
  const w = el.classList.contains('on');

  closePops();

  if(!w) el.classList.add('on');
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



// ==========================================
// OPEN REQUEST DETAIL PAGE
// ==========================================


function openRequestPage(reqId) {

    if (!reqId) {
        console.error("Missing request ID.");
        return;
    }

    window.location.href =
        `/registrar/request_page?id=${encodeURIComponent(reqId)}`;
}




/* ================= SCROLL PROGRESS ================= */

window.addEventListener('scroll', () => {
  const h = document.documentElement.scrollHeight - innerHeight;

  document.getElementById('v4p').style.transform =
    'scaleX(' + (h > 0 ? scrollY / h : 0) + ')';

  document.getElementById('topbar').classList.toggle(
    'sc',
    scrollY > 10
  );
}, {
  passive:true
});


/* ================= INITIALIZATION ================= */

window.addEventListener('DOMContentLoaded', () => {
  renderLog();
  loadHeaderProfile();
  updatePendingBadge();
  loadClaimLogs();

  const nb = document.getElementById('navPendingBadge');

  if(nb){
    nb.textContent =
      REQUESTS.filter(r =>
        r.status === 'Pending' ||
        r.status === 'In Review'
      ).length || 5;
  }
});


/* ================= LAYOUT V5 ================= */

(function(){
  function titles(){
    document.querySelectorAll('.side .nv').forEach(function(n){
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
  document.addEventListener('DOMContentLoaded', titles);

  var on = document.querySelector('.side .nv.on');

  if(on && on.scrollIntoView && innerWidth <= 760){
    try {
      on.scrollIntoView({
        inline:'center',
        block:'nearest'
      });
    } catch(e){}
  }

  function t(){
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

  t();
  setInterval(t, 15000);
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


function formatClaimDate(value) {
    if (!value) return '—';

    const date = new Date(value.replace(' ', 'T'));

    if (Number.isNaN(date.getTime())) return value;

    return new Intl.DateTimeFormat('en-PH', {
        timeZone: 'Asia/Manila',
        month: 'short',
        day: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: true
    }).format(date);
}
