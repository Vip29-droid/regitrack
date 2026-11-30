async function sendTestEmail() {
    const receiver = document.getElementById('testEmailReceiver').value.trim();
    const subject = document.getElementById('testEmailSubject').value.trim();
    const message = document.getElementById('testEmailMessage').value.trim();

    const button = document.getElementById('sendTestEmailButton');
    const status = document.getElementById('testEmailMessageStatus');
    const state = document.getElementById('emailTestState');

    if (!receiver || !subject || !message) {
        status.textContent = 'Please complete all fields.';
        return;
    }

    if (!document.getElementById('testEmailReceiver').checkValidity()) {
        status.textContent = 'Please enter a valid email address.';
        return;
    }

    button.disabled = true;
    button.querySelector('span').textContent = 'Sending...';
    status.textContent = 'Sending test email...';

    try {
        const response = await fetch('/admin/api/settings/test-email', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                receiver: receiver,
                subject: subject,
                message: message
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || 'Failed to send test email.');
        }

        state.textContent = 'Successful';
        state.className = 'pill p3';
        status.textContent = result.message || 'Test email sent successfully.';

    } catch (error) {
        state.textContent = 'Failed';
        state.className = 'pill p4';
        status.textContent = error.message;

    } finally {
        button.disabled = false;
        button.querySelector('span').textContent = 'Send Test Email';
    }
}
