# Medal of Honor: Heroes 2 (PSP) — Arabic Localization Glossary & Rules

## Unified Military Terminology (MSA)
- Campaign: الحملة
- Multiplayer: اللعب الجماعي
- Skirmish: المناوشة
- Arcade: الأركيد
- Options: الإعدادات
- Controls: التحكم
- Audio: الصوت
- Video: الفيديو
- Profile / Profiles: الملف الشخصي / الملفات الشخصية
- Difficulty: الصعوبة (Green: مبتدئ، Veteran: مخضرم، Hero: بطل)
- Mission / Objective / Bonus Objective: المهمة / الهدف / هدف إضافي
- Squad: الفرقة
- Allies / Axis: الحلفاء / المحور
- Deathmatch / Team Deathmatch: معركة الموت / معركة الموت الجماعية
- Infiltration: التسلل
- Capture the Flag: الاستيلاء على العلم
- Reload: إعادة التلقيم
- Crouch / Prone: انحناء / انبطاح
- Melee: قتال قريب
- Medkit: حقيبة إسعاف
- Grenade: قنبلة يدوية
- Ammo: ذخيرة
- Health: الصحة
- Radar: الرادار
- Score / Kills / Deaths: النقاط / القتلى / الوفيات
- Rank / Medal / Ribbon / Award: الرتبة / وسام / شريط / جائزة
- Pause: إيقاف مؤقت
- Continue / Back / Select / Cancel / Confirm: متابعة / رجوع / اختيار / إلغاء / تأكيد
- Yes / No / On / Off: نعم / لا / تشغيل / إيقاف
- Loading...: جاري التحميل...
- Saving...: جاري الحفظ...
- Weapon / Primary / Secondary: سلاح / رئيسي / ثانوي
- Sniper Rifle: بندقية قنص
- Submachine Gun (SMG): رشاش خفيف
- Shotgun: بندقية صيد
- Bazooka / Panzerschreck: بازوكا / بانزرشريك

## Strict Technical Rules
1. Preserve ALL format/control codes EXACTLY (case-sensitive): `%1`, `%2`, `%s`, `%d`, `%i`, `%.2i`, `[$ACTION]`, `{D}`, `{Hr}`, `{Min}`, `{M}`, `{S}`, `{Y}`, `\n`.
2. Output logical UTF-8 Arabic (U+0600-U+06FF) WITHOUT harakat/diacritics and WITHOUT manual RTL reversing.
3. NO lowercase Latin letters (`a-z`) anywhere outside control codes! Any kept acronym, weapon code, or developer personal name in credits MUST be UPPERCASE (e.g. `MP40`, `MG42`, `M1 GARAND`, `OSS`, `V2`, `PSP`, `START`, `DREW STEWART`).
4. Translate all credits job titles (e.g. `LEAD PROGRAMMER:` -> `كبير المبرمجين:`), while keeping developer personal names in UPPERCASE Latin.
5. Keep translations concise (roughly <= English length) to fit PSP UI boxes and file budget.
