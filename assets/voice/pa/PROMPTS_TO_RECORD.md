# Native-Speaker Pakistani Punjabi (Shahmukhi) Prompts to Record

Record these **6 short clips** with a consented native Punjabi (Shahmukhi) speaker
as **16 kHz, mono, 16-bit PCM WAV** and save them directly in `assets/voice/pa/`.
Once placed here, `services/voice/tts.py` (`PrerecordedPromptProvider`) serves them **automatically**!

| Filename | Shahmukhi Script to Read |
|---|---|
| `welcome.wav` | کسان اے آئی وچ جی آیاں نوں۔ تسیں اردو یا پنجابی وچ گل کر سکدے او۔ |
| `ask_district.wav` | تہاڈا کھیت کیہڑے ضلعے وچ اے؟ شیخوپورہ، فیصل آباد، یا بہاولپور؟ |
| `profile_saved.wav` | تہاڈا کھیت پروفائل محفوظ ہو گیا اے تے ہن فعال کھیت اے۔ |
| `missing_evidence.wav` | ہالے ثبوت پورے نہیں نیں۔ ایس لئی میں اندازے نال جواب نہیں دے سکدا۔ |
| `abstention.wav` | موجودہ ثبوت ایس درجہ بندی دی حمایت نہیں کردے، ایس لئی میں کسے اک فصل دی سفارش نہیں کردا۔ |
| `uncertainty.wav` | مینوں تہاڈی گل صاف سمجھ نہیں آئی۔ مہربانی کر کے فیر صاف بولو۔ |

Convert any phone recording (e.g. `.m4a`) with installed `ffmpeg`:
```bash
ffmpeg -i input.m4a -ar 16000 -ac 1 -sample_fmt s16 assets/voice/pa/welcome.wav
```
