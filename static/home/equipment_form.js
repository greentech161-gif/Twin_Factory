document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('equipment-form');
    if (!form) return;

    // 1. القواميس للحساسات
    const kinds = {
        analog: {
            temperature: { label: 'حرارة', units: ['°C', '°F', 'K'] },
            humidity: { label: 'رطوبة', units: ['%'] },
            pressure: { label: 'ضغط', units: ['bar', 'Pa', 'psi'] },
            vibration: { label: 'اهتزاز', units: ['mm/s', 'g'] },
            energy: { label: 'استهلاك الكهرباء', units: ['kWh'] }
        },
        digital: {
            run: { label: 'حالة التشغيل', units: ['0 / 1'] },
            leak: { label: 'إنذار تسرب', units: ['0 / 1'] }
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

        // ترقيم الحساس
        card.querySelector('.js-idx').textContent = sensorList.children.length;

        // زر الحذف
        card.querySelector('.js-remove').addEventListener('click', () => {
            card.remove();
            emptyMessage.hidden = (sensorList.children.length > 0);
            // إعادة الترقيم بعد الحذف
            Array.from(sensorList.children).forEach((child, index) => {
                child.querySelector('.js-idx').textContent = index + 1;
            });
        });

        // تغيير نوع الإشارة (رقمي/تناظري)
        card.querySelectorAll('[data-signal]').forEach(btn => {
            btn.addEventListener('click', e => {
                let signal = e.currentTarget.dataset.signal;
                card.querySelector('.js-signal').value = signal;
                card.querySelectorAll('[data-signal]').forEach(b => b.classList.toggle('is-on', b === btn));
                
                let kindSelect = card.querySelector('.js-kind');
                kindSelect.innerHTML = Object.entries(kinds[signal]).map(([k, v]) => `<option value="${k}">${v.label}</option>`).join('');
                
                kindSelect.onchange = () => {
                    card.querySelector('.js-unit').innerHTML = kinds[signal][kindSelect.value].units.map(u => `<option value="${u}">${u}</option>`).join('');
                };
                kindSelect.onchange(); 
            });
        });
        
        card.querySelector('[data-signal="analog"]').click();
    }

    // ربط زر "إضافة حساس" بالدالة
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
        
        // التحقق من وجود حساس واحد على الأقل
        if (sensorList.children.length === 0) {
            e.preventDefault(); // منع إرسال الفورم
            errorBox.textContent = 'يجب إضافة حساس واحد على الأقل للمعدة.';
            errorBox.hidden = false;
            window.scrollTo({ top: 0, behavior: 'smooth' }); // الصعود لرؤية رسالة الخطأ
        }
    });

    // منع الإرسال بالإنتر بالخطأ
    form.addEventListener('keydown', e => { 
        if (e.key === 'Enter' && e.target.tagName === 'INPUT') e.preventDefault(); 
    });
});