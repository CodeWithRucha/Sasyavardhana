/* Shop pages: shared helpers.
   Product cards now use plain POST forms; the product page quantity form is handled in product-detail.js. */
document.addEventListener('DOMContentLoaded', function () {
    // Show a spinner on add-to-cart buttons while the form submits
    document.querySelectorAll('.product-card form button[type="submit"]').forEach(function (btn) {
        btn.closest('form').addEventListener('submit', function () {
            btn.disabled = true;
            btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
        });
    });
});
