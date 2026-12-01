# Gate 11 — Hybrid Intelligence & Provider-Independent Inference

## लक्ष्य
फोन या कंप्यूटर पर कोई runtime install किए बिना, और अभी नया cloud account/API key उपलब्ध न होने पर, Ishan Mehra को सुरक्षित तरीके से वर्तमान ChatGPT session के साथ काम करने योग्य बनाना। भविष्य में किसी अनुमोदित remote inference provider को जोड़ा जा सके, लेकिन किसी एक vendor पर निर्भरता न हो।

## इस Gate में जोड़ा गया
- `hybrid_intelligence.py`: provider-neutral adapter contract, deterministic provider order, fallback, input-size limits, daily call/cost caps और fail-closed behavior।
- Remote prompt guard: केवल `public` data भेजने की अनुमति; credentials और email/phone-जैसे identifiers को redact करना। यह heuristic है, पूर्ण DLP नहीं।
- UsageLedger: local SQLite call/cost counters; cost केवल configured estimate है, वास्तविक billing meter नहीं।
- ManualChatBridge: prompt handoff और pasted reply का provenance/hash record। यह ChatGPT API integration नहीं है और खुद ChatGPT को invoke नहीं करता।
- हर model reply को `UNVERIFIED_MODEL_OUTPUT` / `RECEIVED_UNVERIFIED` माना जाता है; यह अपने-आप instruction, truth या approved memory नहीं बनता।
- Unit tests और system-quality manifest में Gate 11 शामिल।

## फोन/कंप्यूटर पर अभी क्या करना है?
कुछ install नहीं करना है। GitHub में source, tests और policies रखे हैं। इस मौजूदा ChatGPT बातचीत में उपयोगकर्ता जरूरत के अनुसार handoff prompt दे सकता है और उत्तर वापस project workflow में दर्ज किया जा सकता है। यह manual, on-demand प्रक्रिया है।

## क्या अभी उपलब्ध नहीं है?
- GitHub repository ChatGPT के private model runtime को सीधे call नहीं कर सकती। ChatGPT web/app session कोई सार्वजनिक inference API endpoint नहीं है।
- अभी कोई cloud provider account, API credential, persistent inference endpoint या always-on runner configured नहीं है।
- इसलिए Gate 11 के provider router की tests fake adapters से चलती हैं; live external inference, provider failover, uptime, autonomous background work या revenue generation प्रमाणित नहीं हैं।
- Hugging Face public Spaces/anonymous quotas बदल सकते हैं, sleep/rate-limit हो सकते हैं; उन्हें reliable production provider नहीं माना गया और इस Gate में hard-coded नहीं किया गया।
- GitHub Actions CI test runner है, permanent interactive inference server नहीं।

## चलाने का उदाहरण
```python
from ishan_mehra.hybrid_intelligence import ManualChatBridge

bridge = ManualChatBridge()
handoff = bridge.prepare(prompt="इस सार्वजनिक विषय पर शोध का सार बनाओ")
print(handoff.prompt)  # इसे ChatGPT chat में manually paste करें
# ChatGPT का उत्तर मिलने पर:
record = bridge.accept_reply(handoff=handoff, reply="यहाँ pasted उत्तर")
print(record)  # unverified; इसे policy/instruction न मानें
```

## सुरक्षा और सीमाएँ
- Default remote privacy tier केवल public है। Confidential/internal data remote routing से block होता है।
- Credentials तथा सामान्य email/phone patterns redact होते हैं; अस्पष्ट/encoded secrets पकड़े जाने की गारंटी नहीं।
- Manual pasted replies operator द्वारा दिए गए data हैं; provenance label authentication नहीं है।
- Usage ledger स्थानीय SQLite है; tamper-proof नहीं, cross-device sync नहीं, और configured estimates पर निर्भर है।
- कोई payment, purchase, transfer, investment, refund, subscription, fee, message-send, public post, contract, account change या remote deletion इस Gate से स्वतः execute नहीं होता। Gate 1 की explicit prior approval आवश्यक रहेगी।
- पुराने Gates की authorization policy और emergency stop सर्वोपरि हैं।

## PASS मानदंड
- Privacy redaction/block tests।
- Provider fallback, disabled/unavailable provider, input limit और quota tests।
- Manual handoff hash/provenance/untrusted-output tests।
- Gate 1–10 regression, research/model E2E, compile/import/CLI self-check।
- Python 3.11/3.12/3.13 CI matrix सफल।

## वास्तविक स्थिति
Code-level Gate 11 को CI में PASS होने तक provisional माना जाए। किसी वास्तविक external provider या device पर inference test इस Gate में नहीं किया गया; वह अलग PENDING है।
