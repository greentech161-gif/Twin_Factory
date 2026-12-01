document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('equipment-form');
    if (!form) return;

    // 1. القواميس للحساسات والحدود الطبيعية الافتراضية
    const kinds = {
        analog: {
            temperature: { label: 'حرارة', units: ['°C', '°F', 'K'], min: 15, max: 42 },
            humidity: { label: 'رطوبة', units: ['%'], min: 20, max: 60 },
            pressure: { label: 'ضغط', units: ['bar', 'Pa', 'psi'], min: 1.5, max: 3.5 },
            vibration: { label: 'اهتزاز', units: ['mm/s', 'g'], min: 0, max: 4.5 },
            energy: { label: 'استهلاك الكهرباء', units: ['kWh'], min: 0, max: 100 }
        },
        digital: {
            run: { label: 'حالة التشغيل', units: ['0 / 1'], min: 0, max: 1 },
            leak: { label: 'إنذار تسرب', units: ['0 / 1'], min: 0, max: 0 }
        }
    };

    const sensorList = document.getElementById('sensor-list');
    const sensorTemplate = document.getElementById('sensor-tpl');
    const emptyMessage = document.getElementById('sensor-empty');
    const errorBox = document.getElementById('form-error');

    // 2. منطق الحساسات
    function addSensor() {
        const card = sensorTemplate.content.firstElementChild.cloneNode(true);
        sensorList.appendChild(card);
        emptyMessage.hidden = true;

        card.querySelector('.js-idx').textContent = sensorList.children.length;

        card.querySelector('.js-remove').addEventListener('click', () => {
            card.remove();
            emptyMessage.hidden = (sensorList.children.length > 0);
            Array.from(sensorList.children).forEach((child, index) => {
                child.querySelector('.js-idx').textContent = index + 1;
            });
        });

        card.querySelectorAll('[data-signal]').forEach(btn => {
            btn.addEventListener('click', e => {
                const signal = e.currentTarget.dataset.signal;
                card.querySelector('.js-signal').value = signal;
                card.querySelectorAll('[data-signal]').forEach(b => b.classList.toggle('is-on', b === btn));

                const kindSelect = card.querySelector('.js-kind');
                const unitSelect = card.querySelector('.js-unit');
                const minInput = card.querySelector('.js-min');
                const maxInput = card.querySelector('.js-max');

                kindSelect.innerHTML = Object.entries(kinds[signal])
                    .map(([k, v]) => `<option value="${k}">${v.label}</option>`)
                    .join('');

                kindSelect.onchange = () => {
                    const cfg = kinds[signal][kindSelect.value];
                    unitSelect.innerHTML = cfg.units.map(u => `<option value="${u}">${u}</option>`).join('');
                    if (minInput && cfg.min !== undefined) minInput.value = cfg.min;
                    if (maxInput && cfg.max !== undefined) maxInput.value = cfg.max;
                };
                kindSelect.onchange();
            });
        });

        card.querySelector('[data-signal="analog"]').click();
    }

    const addBtn = document.getElementById('add-sensor');
    if (addBtn) {
        addBtn.addEventListener('click', addSensor);
    }

    // 3. ربط الجهاز
    const methodSelect = document.getElementById('dev-method');
    const devWrap = document.getElementById('dev-address-wrap');
    if (methodSelect && devWrap) {
        methodSelect.addEventListener('change', () => {
            devWrap.hidden = (methodSelect.value === 'manual');
        });
    }

    // 4. التحقق قبل الإرسال
    form.addEventListener('submit', function (e) {
        errorBox.hidden = true;

        if (sensorList.children.length === 0) {
            e.preventDefault();
            errorBox.textContent = 'يجب إضافة حساس واحد على الأقل للمعدة.';
            errorBox.hidden = false;
            window.scrollTo({ top: 0, behavior: 'smooth' });
            return;
        }

        const mins = form.querySelectorAll('.js-min');
        const maxs = form.querySelectorAll('.js-max');
        for (let i = 0; i < mins.length; i++) {
            const minVal = parseFloat(mins[i].value);
            const maxVal = parseFloat(maxs[i].value);
            if (!Number.isNaN(minVal) && !Number.isNaN(maxVal) && minVal > maxVal) {
                e.preventDefault();
                errorBox.textContent = `في الحساس رقم (${i + 1}): الحد الأدنى الطبيعي لا يمكن أن يكون أكبر من الحد الأعلى الطبيعي.`;
                errorBox.hidden = false;
                window.scrollTo({ top: 0, behavior: 'smooth' });
                return;
            }
        }
    });

    form.addEventListener('keydown', e => {
        if (e.key === 'Enter' && e.target.tagName === 'INPUT') e.preventDefault();
    });
});