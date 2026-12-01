(function () {
    const form = document.getElementById('line-form');
    if (!form) return;
    const name = document.getElementById('line-name');
    const errBox = document.getElementById('form-error');

    form.addEventListener('submit', function (e) {
        if (!name.value.trim()) {
            e.preventDefault();
            errBox.textContent = 'اسم خط الإنتاج مطلوب.';
            errBox.hidden = false;
            name.closest('.frm-field').classList.add('has-error');
            name.focus();
        }
    });

    name.addEventListener('input', function () {
        if (name.value.trim()) {
            errBox.hidden = true;
            name.closest('.frm-field').classList.remove('has-error');
        }
    });
})();