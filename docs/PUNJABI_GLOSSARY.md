# Punjabi Shahmukhi interface glossary

Punjabi uses Shahmukhi and the local Nastaliq-capable font stack. These curated strings are deterministic and stored separately from Urdu. Suggested terms include:

| English | Punjabi Shahmukhi |
|---|---|
| Better crops, better decisions | چنگیاں فصلاں، چنگے فیصلے۔ |
| Farm profile | تہاڈے کھیت دی معلومات |
| Climate intelligence | موسم دی معلومات |
| Crop rotation | فصلاں دی ادلا بدلی |
| AI farm assistant | اے آئی کھیتی مددگار |
| Planning dashboard | کھیتی دی منصوبہ بندی |
| Saved farms | محفوظ کھیت |
| Create new farm | نواں کھیت بناؤ |
| Save farm profile | کھیت دی معلومات محفوظ کرو |
| Wheat | کنک |
| Chickpea | چھولے |
| Mustard | سرہوں |
| Rice/paddy | جھونا |
| Maize | مکئی |
| Mung bean | مونگ |
| Unknown | پتا نئیں |
| Rainfed | بارانی / مینہ تے دارومدار |

Translation keys live in `ui/translations_pa.py`; add any future farmer-facing string to the English, Urdu and Punjabi dictionaries and maintain the same format placeholders. Language IDs (`en`, `ur`, `pa`) and stable domain identifiers are independent from their visible labels. Localized crop/district labels must not be written to SQLite. The wording has not been validated by a native Punjabi-speaking farmer or professional translator; do not describe it as field-validated.
