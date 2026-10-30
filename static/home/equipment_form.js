// صفحة إضافة معدة: التنقل بين الخطوات + الحساسات + الملخص
(function () {

    // ============================================================
    // 1) البيانات: أنواع القياس ووحدات كل نوع
    //    لإضافة نوع جديد أضيفي سطراً هنا فقط
    // ============================================================
    var analogKinds = {
        temperature: { label: 'حرارة',             units: ['°C', '°F', 'K'] },
        humidity:    { label: 'رطوبة',             units: ['%'] },
        pressure:    { label: 'ضغط',               units: ['bar', 'hPa', 'Pa', 'psi'] },
        vibration:   { label: 'اهتزاز',            units: ['mm/s', 'g'] },
        energy:      { label: 'استهلاك الكهرباء',  units: ['kWh', 'MWh', 'Wh'] },
        voltage:     { label: 'الجهد',             units: ['V'] },
        current:     { label: 'التيار',            units: ['A'] },
    };

    var digitalKinds = {
        run:       { label: 'حالة التشغيل',   units: ['0 / 1'] },
        leak:      { label: 'إنذار تسرب',     units: ['0 / 1'] }
    };

    // ترجع قائمة الأنواع حسب طبيعة الإشارة (analog أو digital)
    function getKinds(signal) {
        if (signal === 'digital') {
            return digitalKinds;
        }
        return analogKinds;
    }

    function signalName(signal) {
        if (signal === 'digital') {
            return 'رقمي';
        }
        return 'تناظري';
    }

    // الصفحة عربية، فنلف الوحدات برمزين خفيين
    // عشان تظهر "°C" و "0 / 1" بالترتيب الصحيح
    function ltr(text) {
        return '\u202A' + text + '\u202C';
    }


    // ============================================================
    // 2) العناصر اللي نحتاجها من الصفحة
    // ============================================================
    var form = document.getElementById('equipment-form');
    if (!form) {
        return; // لو الصفحة ما فيها الفورم، لا نسوي شيء
    }

    var panels = form.querySelectorAll('.frm-panel');       // الخطوات الأربع
    var stepItems = document.querySelectorAll('#steps li'); // دوائر الخطوات في الأعلى
    var prevBtn = document.getElementById('btn-prev');
    var nextBtn = document.getElementById('btn-next');
    var saveBtn = document.getElementById('btn-save');
    var sensorList = document.getElementById('sensor-list');
    var sensorTemplate = document.getElementById('sensor-tpl');
    var emptyMessage = document.getElementById('sensor-empty');
    var errorBox = document.getElementById('form-error');

    var currentStep = 1;


    // ============================================================
    // 3) رسائل الخطأ
    // ============================================================
    function clearError() {
        errorBox.hidden = true;
        var redFields = document.querySelectorAll('.has-error');
        for (var i = 0; i < redFields.length; i++) {
            redFields[i].classList.remove('has-error');
        }
    }

    // field اختياري: الحقل اللي نلوّنه بالأحمر ونحط المؤشر عليه
    function showError(message, field) {
        clearError();
        errorBox.textContent = message;
        errorBox.hidden = false;
        if (field) {
            field.closest('.frm-field').classList.add('has-error');
            field.focus();
        }
    }


    // ============================================================
    // 4) التنقل بين الخطوات
    // ============================================================
    function showStep(n, scrollUp) {
        currentStep = n;
        clearError();

        // نظهر الخطوة المطلوبة ونخفي الباقي
        for (var i = 0; i < panels.length; i++) {
            panels[i].hidden = (i + 1 !== n);
        }

        // نلوّن دوائر الخطوات
        for (var j = 0; j < stepItems.length; j++) {
            var number = j + 1;
            stepItems[j].classList.toggle('is-current', number === n);
            stepItems[j].classList.toggle('is-done', number < n);
            stepItems[j].setAttribute('aria-current', number === n ? 'step' : 'false');
        }

        // الأزرار: السابق يختفي في أول خطوة، وحفظ يظهر في آخر خطوة
        prevBtn.hidden = (n === 1);
        nextBtn.hidden = (n === panels.length);
        saveBtn.hidden = (n !== panels.length);

        if (n === panels.length) {
            buildSummary();
        }
        if (scrollUp) {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    }

    // نتأكد أن الخطوة مكتملة قبل الانتقال للي بعدها
    function isStepValid(n) {
        if (n === 1) {
            var nameField = document.getElementById('eq-name');
            if (nameField.value.trim() === '') {
                showError('اسم المعدة مطلوب.', nameField);
                return false;
            }
        }

        if (n === 2) {
            var cards = sensorList.querySelectorAll('.frm-sensor');
            if (cards.length === 0) {
                showError('أضيف حساساً واحداً على الأقل.', null);
                return false;
            }
            for (var i = 0; i < cards.length; i++) {
                var sensorName = cards[i].querySelector('.js-name');
                if (sensorName.value.trim() === '') {
                    showError('اكتب اسماً لكل حساس.', sensorName);
                    return false;
                }
            }
        }

        return true;
    }

    nextBtn.addEventListener('click', function () {
        if (isStepValid(currentStep)) {
            showStep(currentStep + 1, true);
        }
    });

    prevBtn.addEventListener('click', function () {
        showStep(currentStep - 1, true);
    });


    // ============================================================
    // 5) الحساسات
    // ============================================================

    // نعبّي قائمة "الوحدة" حسب نوع القياس المختار
    function fillUnits(card) {
        var signal = card.querySelector('.js-signal').value;
        var kind = card.querySelector('.js-kind').value;
        var units = getKinds(signal)[kind].units;
        var unitSelect = card.querySelector('.js-unit');

        unitSelect.innerHTML = '';
        for (var i = 0; i < units.length; i++) {
            var option = document.createElement('option');
            option.value = units[i];
            option.textContent = ltr(units[i]);
            unitSelect.appendChild(option);
        }
    }

    // نعبّي قائمة "نوع القياس" حسب طبيعة الإشارة
    function fillKinds(card, signal, selectedKind) {
        var kinds = getKinds(signal);
        var kindSelect = card.querySelector('.js-kind');

        kindSelect.innerHTML = '';
        for (var key in kinds) {
            var option = document.createElement('option');
            option.value = key;
            option.textContent = kinds[key].label;
            kindSelect.appendChild(option);
        }
        if (selectedKind) {
            kindSelect.value = selectedKind;
        }
        fillUnits(card);
    }

    // نضبط البطاقة على تناظري أو رقمي
    function setSignal(card, signal, selectedKind) {
        card.querySelector('.js-signal').value = signal; // الحقل المخفي اللي يرسل للسيرفر

        // نلوّن الزر المختار
        var buttons = card.querySelectorAll('[data-signal]');
        for (var i = 0; i < buttons.length; i++) {
            buttons[i].classList.toggle('is-on', buttons[i].dataset.signal === signal);
        }

        fillKinds(card, signal, selectedKind);

        // حقول المدى وحد التنبيه تظهر للتناظري فقط
        var analogFields = card.querySelectorAll('.js-analog');
        for (var j = 0; j < analogFields.length; j++) {
            analogFields[j].hidden = (signal === 'digital');
        }
    }

    // نرقّم البطاقات ونخفي رسالة "لم تُضف أي حساس" لو فيه بطاقات
    function numberSensors() {
        var cards = sensorList.querySelectorAll('.frm-sensor');
        for (var i = 0; i < cards.length; i++) {
            cards[i].querySelector('.js-idx').textContent = i + 1;
        }
        emptyMessage.hidden = (cards.length > 0);
    }

    // نضيف بطاقة حساس جديدة
    function addSensor(signal, kind) {
        // ننسخ البطاقة من القالب المخفي في الصفحة
        var card = sensorTemplate.content.firstElementChild.cloneNode(true);

        setSignal(card, signal, kind);

        // في الإضافة السريعة نكتب الاسم تلقائياً (مثل "حرارة")
        if (kind) {
            card.querySelector('.js-name').value = getKinds(signal)[kind].label;
        }

        // أزرار هذي البطاقة
        card.querySelector('.js-remove').addEventListener('click', function () {
            card.remove();
            numberSensors();
        });

        var signalButtons = card.querySelectorAll('[data-signal]');
        for (var i = 0; i < signalButtons.length; i++) {
            signalButtons[i].addEventListener('click', function (e) {
                setSignal(card, e.currentTarget.dataset.signal);
            });
        }

        card.querySelector('.js-kind').addEventListener('change', function () {
            fillUnits(card);
        });

        sensorList.appendChild(card);
        numberSensors();
        clearError();
    }

    // زر "إضافة حساس"
    document.getElementById('add-sensor').addEventListener('click', function () {
        addSensor('analog');
    });

    // أزرار "الإضافة السريعة" (مثل data-quick="analog:temperature")
    var quickButtons = document.querySelectorAll('[data-quick]');
    for (var q = 0; q < quickButtons.length; q++) {
        quickButtons[q].addEventListener('click', function (e) {
            var parts = e.currentTarget.dataset.quick.split(':');
            addSensor(parts[0], parts[1]);
        });
    }


    // ============================================================
    // 6) ربط الجهاز: حقل العنوان يظهر لو الطريقة مو "يدوي"
    // ============================================================
    var methodSelect = document.getElementById('dev-method');
    var addressBox = document.getElementById('dev-address-wrap');

    methodSelect.addEventListener('change', function () {
        addressBox.hidden = (methodSelect.value === 'manual');
    });


    // ============================================================
    // 7) الملخص (الخطوة الأخيرة)
    // ============================================================

    // قيمة حقل نصي
    function getValue(id) {
        return document.getElementById(id).value.trim();
    }

    // النص الظاهر في قائمة منسدلة (مثل "خط التعبئة" بدل رقمه)
    function getSelectedText(id) {
        var select = document.getElementById(id);
        return select.options[select.selectedIndex].text;
    }

    // نضيف سطراً للملخص، ونتجاهله لو القيمة فاضية
    function addRow(list, label, value) {
        if (!value) {
            return;
        }
        var dt = document.createElement('dt');
        dt.textContent = label;
        var dd = document.createElement('dd');
        dd.textContent = value;
        list.appendChild(dt);
        list.appendChild(dd);
    }

    function buildSummary() {
        var eqList = document.getElementById('sum-eq');
        eqList.textContent = '';
        addRow(eqList, 'اسم المعدة', getValue('eq-name'));
        addRow(eqList, 'الرمز', getValue('eq-code'));
        addRow(eqList, 'نوع المعدة', getValue('eq-type'));
        addRow(eqList, 'خط الإنتاج', getSelectedText('eq-line'));
        addRow(eqList, 'الموقع', getValue('eq-location'));
        if (getValue('eq-power')) {
            addRow(eqList, 'القدرة المقننة', ltr(getValue('eq-power') + ' kW'));
        }
        addRow(eqList, 'تاريخ التركيب', getValue('eq-date'));
        addRow(eqList, 'الوصف', getValue('eq-desc'));

        // الحساسات
        var sensorSummary = document.getElementById('sum-sensors');
        sensorSummary.textContent = '';
        var cards = sensorList.querySelectorAll('.frm-sensor');
        document.getElementById('sum-count').textContent = cards.length;

        for (var i = 0; i < cards.length; i++) {
            var card = cards[i];
            var kindSelect = card.querySelector('.js-kind');
            var kindText = kindSelect.options[kindSelect.selectedIndex].text;
            var signal = card.querySelector('.js-signal').value;
            var unit = card.querySelector('.js-unit').value;

            var item = document.createElement('li');
            var title = document.createElement('span');
            title.textContent = card.querySelector('.js-name').value.trim() + ' · ' + kindText;
            var tag = document.createElement('span');
            tag.className = 'frm-tag';
            tag.textContent = signalName(signal) + ' · ' + ltr(unit);

            item.appendChild(title);
            item.appendChild(tag);
            sensorSummary.appendChild(item);
        }

        // ربط الجهاز
        var deviceList = document.getElementById('sum-dev');
        deviceList.textContent = '';
        addRow(deviceList, 'رقم الجهاز', getValue('dev-id'));
        addRow(deviceList, 'طريقة الربط', getSelectedText('dev-method'));
        if (methodSelect.value !== 'manual') {
            addRow(deviceList, 'العنوان / الموضوع', getValue('dev-address'));
        }
    }


    // ============================================================
    // 8) الإرسال
    // ============================================================

    // Enter داخل حقل نصي يرسل الفورم عادةً، نمنعه عشان ما يُرسل بنص الطريق
    form.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && e.target.tagName === 'INPUT') {
            e.preventDefault();
        }
    });

    // قبل الإرسال نتأكد من الخطوات كلها، ولو ناقصة نرجع لها
    form.addEventListener('submit', function (e) {
        for (var n = 1; n < panels.length; n++) {
            if (!isStepValid(n)) {
                e.preventDefault();
                showStep(n, true);
                isStepValid(n);
                return;
            }
        }
    });


    // ============================================================
    // 9) تشغيل الصفحة
    // ============================================================
    numberSensors();
    showStep(1, false);

})();