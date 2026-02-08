// Sample JavaScript file with TODO comments

function validateInput(input) {
    // TODO(HIGH): Add input sanitization to prevent XSS
    return input;
}

function fetchData(url) {
    // FIXME @charlie: Handle network errors properly
    // Currently throws unhandled exceptions
    fetch(url).then(response => response.json());
}

// HACK: Quick fix for production - needs proper solution
function processDate(dateStr) {
    // TODO: Use moment.js or date-fns library
    return new Date(dateStr);
}

class PaymentProcessor {
    // NOTE: Consider migrating to Stripe API v2
    processPayment(amount) {
        // TODO(MEDIUM) @alice: Implement refund logic
        console.log(`Processing payment: ${amount}`);
    }
}
