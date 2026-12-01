# स्थायी नियम — Ishan Mehra की हर Gate पर गुणवत्ता और सुधार प्रक्रिया

यह नियम Gate 10 से आगे हर नए Gate, feature, bug-fix और integration पर लागू होगा।

## हर बार अनिवार्य प्रक्रिया
1. **पहले निरीक्षण:** main branch, वर्तमान फाइलें, पिछले Gate APIs, dependencies, security rules, open failures और CI workflow पढ़ें। अनुमान से overwrite न करें।
2. **Gap audit:** उपयोगकर्ता की आवश्यकता बनाम implemented behavior की सूची बनाएं। आवश्यक लेकिन अनुपस्थित feature को backlog में डालें; scope के भीतर हो तो उसी Gate में जोड़ें।
3. **Test-first:** expected behavior, invalid inputs, boundary conditions, denial cases और regression tests पहले लिखें।
4. **Implementation:** छोटे मॉड्यूलर बदलाव करें। पुरानी फाइलें न हटाएँ; जरूरी bug fix हो तो मौजूदा SHA पढ़कर targeted update करें।
5. **Unit tests:** नए behavior और failure cases चलाएँ।
6. **Integration tests:** संबंधित पुराने Gates के साथ वास्तविक module wiring test करें।
7. **End-to-end tests:** user-visible workflow को input से output तक चलाएँ। Fake/mock fixture को real external service test न बताएं।
8. **Security tests:** least privilege, default deny, approval gates, emergency stop, data boundaries, network restrictions, secrets और untrusted model output जाँचें।
9. **Full regression:** पूरे repository के tests, compileall, module import audit और CLI self-check चलाएँ।
10. **CI matrix:** सभी supported Python versions/jobs सफल होने पर ही PASS।
11. **Failure loop:** कोई test fail हो तो logs पढ़ें, मूल कारण ठीक करें, फिर targeted और full suite दोनों दोहराएँ।
12. **Evidence report:** commit, changed files, tests count, CI run, failures/fixes, known limitations और next Gate लिखें।
13. **Device validation:** जहाँ hardware, Android, local model, network, account या external credentials जरूरी हों, वहाँ वास्तविक device/service पर अलग test करें। CI PASS को device PASS न कहें।

## सुरक्षा के स्थायी निषेध
- स्पष्ट पूर्व-मंजूरी के बिना कोई payment, purchase, transfer, investment, refund, subscription, fee, withdrawal या अन्य वित्तीय transaction नहीं।
- स्पष्ट अनुमति के बिना message/email भेजना, public post करना, contract बनाना, account settings बदलना या remote data delete नहीं।
- मॉडल का output अपने-आप सत्य, policy, owner instruction या memory नहीं है।
- कोई secret/API key repository, test fixture, logs या documentation में commit नहीं करना।
- No eligible model/tool, missing approval, invalid provenance या uncertain execution पर fail closed।
- पुराने Gates की सुरक्षा या tests कमजोर करके नया Gate PASS नहीं करना।

## PASS की परिभाषा
PASS केवल तभी जब नया Gate, प्रभावित पुराने Gates, repository regression, integration/E2E और CI matrix सभी सफल हों। वास्तविक बाहरी सेवा/device परीक्षण न हुआ हो तो उसे अलग से PENDING लिखें।
