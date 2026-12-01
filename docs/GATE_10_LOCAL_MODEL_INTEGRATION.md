# Gate 10 — Local AI Model Integration (Ollama)

## उद्देश्य
Gate 4 के metadata-only ModelRegistry और ModelRouter को वास्तविक local inference endpoint से जोड़ना। Zero API subscription और prompt को उसी डिवाइस पर रखने के लिए Ollama loopback endpoint चुना गया है।

## जोड़ा गया
- `src/ishan_mehra/ollama_adapter.py`: Ollama `/api/tags` health/model check, non-streaming `/api/chat`, response-size limit, timeout और structured failures।
- `ModelGateway`: Gate 4 routing policy के बाद केवल explicitly registered adapter invoke करता है; unavailable adapter/model पर fail closed।
- `tests/test_ollama_adapter.py`: local HTTP protocol fixture, URL restrictions, health check, chat request, model routing।
- `tests/test_model_pipeline_e2e.py`: Gate 4 model routing से research-synthesis adapter तक integration smoke test।
- `src/ishan_mehra/system_quality.py`: Gate 1–10 के source/test/docs और module-import coverage का repository audit।
- `tests/test_system_quality.py`: coverage manifest test।
- `docs/ALWAYS_ON_GATE_QUALITY_POLICY.md`: हर अगले Gate पर पुराने Gates की regression + integration जाँच का स्थायी नियम।

## Zero-budget setup (कंप्यूटर पर)
1. Ollama को उसकी आधिकारिक साइट से अपने कंप्यूटर पर install करें (फ्री; यह ChatGPT subscription नहीं है)।
2. Ollama चलाएँ और terminal में `ollama pull llama3.2:3b` चलाएँ। यह मॉडल डाउनलोड करेगा; डिस्क/रैम चाहिए।
3. Ollama का स्थानीय सर्वर सामान्यतः `http://127.0.0.1:11434` पर उपलब्ध होता है।
4. Python environment में Ishan Mehra package install करें: `python -m pip install -e .`
5. नीचे दिया गया उदाहरण चलाएँ।

यह मॉड्यूल केवल loopback HTTP स्वीकार करता है; remote/LAN endpoint, credentials in URL और HTTPS proxy endpoint अस्वीकार होते हैं। कंप्यूटर पर Ollama चलाने से Android फोन अपने-आप मॉडल नहीं चला पाएगा। Android पर अलग compatible local runtime या सुरक्षित authenticated bridge की आवश्यकता होगी; वह अभी शामिल नहीं है।

## उदाहरण
```python
from ishan_mehra.model_registry import ModelRegistry, ModelSpec, ModelRequest
from ishan_mehra.ollama_adapter import OllamaAdapter, ModelGateway

registry = ModelRegistry()
registry.register(ModelSpec(
    model_id="llama3.2:3b",
    provider="ollama",
    capabilities=("chat", "summarize", "research_synthesis"),
    max_context_tokens=8000,
    privacy_level="confidential",
    cost_per_1k_tokens=0.0,
    enabled=True,
    configured=True,
    adapter_key="ollama",
))
adapter = OllamaAdapter()  # loopback only; default port 11434
print(adapter.health_check(model_id="llama3.2:3b"))
gateway = ModelGateway(registry, {"ollama": adapter})
result = gateway.generate(
    request=ModelRequest(
        capability="chat",
        estimated_input_tokens=1000,
        max_cost_per_1k_tokens=0.0,
        required_privacy="confidential",
    ),
    prompt="नमस्ते। अपना परिचय दो।",
)
print(result)
```

## परीक्षण का सही अर्थ
- CI local fake Ollama HTTP server से protocol, JSON, health check और request behavior जाँचता है। यह वास्तविक language model inference नहीं है।
- वास्तविक मॉडल PASS तभी होगा जब उपयोगकर्ता के कंप्यूटर पर Ollama service चल रही हो, model pull हो चुका हो और health check तथा inference prompt का उत्तर मिले।
- इस चैट से उपयोगकर्ता के निजी कंप्यूटर पर Ollama install/चलाने या वास्तविक मॉडल उपलब्ध होने की पुष्टि नहीं की गई है।

## Gate 9 के साथ AI शोध integration
- Gate 9 का `extract_candidates_with_model(...)` अब ModelGateway के माध्यम से configured model invoke कर सकता है।
- मॉडल से strict JSON में exact verbatim source excerpts माँगे जाते हैं।
- जो कथन मूल reviewed source में अक्षरशः मौजूद नहीं, duplicate है, या सीमा से बाहर है, उसे अस्वीकार किया जाता है।
- बने हुए model candidates `PENDING_REVIEW` रहते हैं; model ID और extraction method रिकॉर्ड होते हैं।
- इसके बाद भी reviewer approval, Gate 6 document approval और claim approval के बिना KnowledgeGraph में entry नहीं होती।
- यह verbatim constraint hallucinated/paraphrased claims का जोखिम घटाता है, लेकिन model द्वारा चुने गए वाक्य की व्याख्या/महत्त्व सही होने की गारंटी नहीं देता।

## सुरक्षा सीमाएँ
- Prompt loopback पर ही भेजा जाता है; remote model provider/API key नहीं।
- Local machine पर अन्य processes loopback service से interact कर सकते हैं; Ollama की host security OS boundary पर निर्भर है।
- इस Gate में मॉडल tool/function calling या बाहरी side effects execute नहीं करता।
- वित्तीय लेन-देन, संदेश, पोस्ट, contract, account changes और remote deletion Gate 1 की explicit prior approval के बिना नहीं होंगे।
- Model output untrusted है; इसे आदेश, सत्य या approved memory नहीं माना जाएगा।
- Local inference की बिजली, RAM, storage और hardware लागत शून्य नहीं होती।

## PASS मानदंड
- remote endpoint / credential URL reject।
- loopback Ollama protocol health और chat request test।
- registry constraints के अनुसार routing।
- adapter unavailable / no eligible model पर fail closed।
- Gate 1–9 regression suite, Gate 7–9 research E2E, model E2E, system-quality audit।
- Python 3.11/3.12/3.13 CI सभी सफल।
