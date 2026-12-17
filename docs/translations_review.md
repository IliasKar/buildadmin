# Translation table for review

Draft translations of every fixed message the bot sends. English is the source text.

**How to review.** Check wording and tone. Do not change anything inside `{braces}`, because those are filled in by the program. Keep `ok` and `/cancel` exactly as written. `<br>` marks a line break in the message.

**Choices made (please confirm or change):**
- Polite form used (German *Sie*, Italian *Lei*, Spanish *usted*, French *vous*, Greek plural).
- Portuguese is European Portuguese (*ficheiro*, *guardar*). Brazilian wording would differ (*arquivo*, *salvar*).
- Chinese is Simplified.
- Native review is most useful for Greek, Hindi, Thai and Chinese.
- Bill types are stored in English in the CSV. The translated names in section B are only for display in the chat.

## A. Messages

### A1. `file_saved`
Used in: `msg_file_saved`. 

| Language | Text |
|---|---|
| English | ✅ File received and saved.<br><br>File: {filename} |
| Greek | ✅ Το αρχείο ελήφθη και αποθηκεύτηκε.<br><br>Αρχείο: {filename} |
| German | ✅ Datei empfangen und gespeichert.<br><br>Datei: {filename} |
| French | ✅ Fichier reçu et enregistré.<br><br>Fichier : {filename} |
| Italian | ✅ File ricevuto e salvato.<br><br>File: {filename} |
| Portuguese (Portugal) | ✅ Ficheiro recebido e guardado.<br><br>Ficheiro: {filename} |
| Spanish | ✅ Archivo recibido y guardado.<br><br>Archivo: {filename} |
| Hindi | ✅ फ़ाइल प्राप्त हुई और सहेज ली गई।<br><br>फ़ाइल: {filename} |
| Thai | ✅ ได้รับไฟล์และบันทึกเรียบร้อยแล้ว<br><br>ไฟล์: {filename} |
| Chinese (Simplified) | ✅ 文件已接收并保存。<br><br>文件：{filename} |

### A2. `image_saved`
Used in: `msg_image_saved`. 

| Language | Text |
|---|---|
| English | ✅ Image received and saved.<br><br>File: {filename} |
| Greek | ✅ Η εικόνα ελήφθη και αποθηκεύτηκε.<br><br>Αρχείο: {filename} |
| German | ✅ Bild empfangen und gespeichert.<br><br>Datei: {filename} |
| French | ✅ Image reçue et enregistrée.<br><br>Fichier : {filename} |
| Italian | ✅ Immagine ricevuta e salvata.<br><br>File: {filename} |
| Portuguese (Portugal) | ✅ Imagem recebida e guardada.<br><br>Ficheiro: {filename} |
| Spanish | ✅ Imagen recibida y guardada.<br><br>Archivo: {filename} |
| Hindi | ✅ छवि प्राप्त हुई और सहेज ली गई।<br><br>फ़ाइल: {filename} |
| Thai | ✅ ได้รับรูปภาพและบันทึกเรียบร้อยแล้ว<br><br>ไฟล์: {filename} |
| Chinese (Simplified) | ✅ 图片已接收并保存。<br><br>文件：{filename} |

### A3. `analysing`
Used in: `msg_analysing`. 

| Language | Text |
|---|---|
| English | 🔍 Analysing the document, please wait... |
| Greek | 🔍 Ανάλυση του εγγράφου, παρακαλώ περιμένετε... |
| German | 🔍 Das Dokument wird analysiert, bitte warten... |
| French | 🔍 Analyse du document en cours, veuillez patienter... |
| Italian | 🔍 Analisi del documento in corso, attendere prego... |
| Portuguese (Portugal) | 🔍 A analisar o documento, por favor aguarde... |
| Spanish | 🔍 Analizando el documento, por favor espere... |
| Hindi | 🔍 दस्तावेज़ का विश्लेषण किया जा रहा है, कृपया प्रतीक्षा करें... |
| Thai | 🔍 กำลังวิเคราะห์เอกสาร โปรดรอสักครู่... |
| Chinese (Simplified) | 🔍 正在分析文档，请稍候…… |

### A4. `ocr_failed`
Used in: `msg_ocr_failed`. The code currently says "from the PDF"; this text says "document" because images are analysed too.

| Language | Text |
|---|---|
| English | ⚠ Could not extract any text from the document. The file may be a scanned image with low quality or an unsupported format. |
| Greek | ⚠ Δεν ήταν δυνατή η εξαγωγή κειμένου από το έγγραφο. Το αρχείο μπορεί να είναι σαρωμένη εικόνα χαμηλής ποιότητας ή να έχει μη υποστηριζόμενη μορφή. |
| German | ⚠ Aus dem Dokument konnte kein Text extrahiert werden. Die Datei ist möglicherweise ein Scan von geringer Qualität oder hat ein nicht unterstütztes Format. |
| French | ⚠ Impossible d'extraire du texte du document. Le fichier est peut-être une image numérisée de mauvaise qualité ou dans un format non pris en charge. |
| Italian | ⚠ Impossibile estrarre il testo dal documento. Il file potrebbe essere una scansione di bassa qualità o in un formato non supportato. |
| Portuguese (Portugal) | ⚠ Não foi possível extrair texto do documento. O ficheiro pode ser uma imagem digitalizada de baixa qualidade ou ter um formato não suportado. |
| Spanish | ⚠ No se pudo extraer texto del documento. Es posible que el archivo sea una imagen escaneada de baja calidad o tenga un formato no compatible. |
| Hindi | ⚠ दस्तावेज़ से कोई पाठ नहीं निकाला जा सका। हो सकता है कि फ़ाइल कम गुणवत्ता वाली स्कैन की गई छवि हो या असमर्थित प्रारूप में हो। |
| Thai | ⚠ ไม่สามารถดึงข้อความจากเอกสารได้ ไฟล์อาจเป็นภาพสแกนคุณภาพต่ำหรือเป็นรูปแบบที่ไม่รองรับ |
| Chinese (Simplified) | ⚠ 无法从文档中提取任何文字。该文件可能是低质量的扫描图像，或格式不受支持。 |

### A5. `ocr_error`
Used in: `msg_ocr_error`. 

| Language | Text |
|---|---|
| English | ⚠ Something went wrong while analysing the document. Please make sure it is a readable PDF or image. |
| Greek | ⚠ Παρουσιάστηκε σφάλμα κατά την ανάλυση του εγγράφου. Βεβαιωθείτε ότι πρόκειται για αναγνώσιμο PDF ή εικόνα. |
| German | ⚠ Bei der Analyse des Dokuments ist ein Fehler aufgetreten. Bitte stellen Sie sicher, dass es sich um ein lesbares PDF oder Bild handelt. |
| French | ⚠ Une erreur s'est produite lors de l'analyse du document. Veuillez vous assurer qu'il s'agit d'un PDF ou d'une image lisible. |
| Italian | ⚠ Si è verificato un errore durante l'analisi del documento. Verifichi che si tratti di un PDF o di un'immagine leggibile. |
| Portuguese (Portugal) | ⚠ Ocorreu um erro ao analisar o documento. Certifique-se de que é um PDF ou uma imagem legível. |
| Spanish | ⚠ Se produjo un error al analizar el documento. Asegúrese de que sea un PDF o una imagen legible. |
| Hindi | ⚠ दस्तावेज़ का विश्लेषण करते समय कुछ गड़बड़ हो गई। कृपया सुनिश्चित करें कि यह पढ़ने योग्य PDF या छवि है। |
| Thai | ⚠ เกิดข้อผิดพลาดระหว่างวิเคราะห์เอกสาร โปรดตรวจสอบว่าเป็น PDF หรือรูปภาพที่อ่านได้ |
| Chinese (Simplified) | ⚠ 分析文档时出错。请确保它是可读的 PDF 或图片。 |

### A6. `unsupported_file`
Used in: `msg_unsupported_file`. 

| Language | Text |
|---|---|
| English | ⚠ Unsupported file type. Please send a PDF or an image (JPG, PNG, TIFF, WEBP). |
| Greek | ⚠ Μη υποστηριζόμενος τύπος αρχείου. Στείλτε PDF ή εικόνα (JPG, PNG, TIFF, WEBP). |
| German | ⚠ Nicht unterstützter Dateityp. Bitte senden Sie ein PDF oder ein Bild (JPG, PNG, TIFF, WEBP). |
| French | ⚠ Type de fichier non pris en charge. Veuillez envoyer un PDF ou une image (JPG, PNG, TIFF, WEBP). |
| Italian | ⚠ Tipo di file non supportato. Invii un PDF o un'immagine (JPG, PNG, TIFF, WEBP). |
| Portuguese (Portugal) | ⚠ Tipo de ficheiro não suportado. Envie um PDF ou uma imagem (JPG, PNG, TIFF, WEBP). |
| Spanish | ⚠ Tipo de archivo no compatible. Envíe un PDF o una imagen (JPG, PNG, TIFF, WEBP). |
| Hindi | ⚠ असमर्थित फ़ाइल प्रकार। कृपया PDF या छवि (JPG, PNG, TIFF, WEBP) भेजें। |
| Thai | ⚠ ไม่รองรับประเภทไฟล์นี้ โปรดส่งไฟล์ PDF หรือรูปภาพ (JPG, PNG, TIFF, WEBP) |
| Chinese (Simplified) | ⚠ 不支持的文件类型。请发送 PDF 或图片（JPG、PNG、TIFF、WEBP）。 |

### A7. `bill_summary`
Used in: `msg_bill_summary`. {bill_type} is shown as the translated bill-type name (see section B); the other values are shown as extracted.

| Language | Text |
|---|---|
| English | 📄 Bill Analysis<br><br>1. Bill type: {bill_type}<br>2. Issuer: {issuer}<br>3. Issue date: {issue_date}<br>4. Amount: {amount} |
| Greek | 📄 Ανάλυση λογαριασμού<br><br>1. Τύπος λογαριασμού: {bill_type}<br>2. Εκδότης: {issuer}<br>3. Ημερομηνία έκδοσης: {issue_date}<br>4. Ποσό: {amount} |
| German | 📄 Rechnungsanalyse<br><br>1. Rechnungsart: {bill_type}<br>2. Aussteller: {issuer}<br>3. Ausstellungsdatum: {issue_date}<br>4. Betrag: {amount} |
| French | 📄 Analyse de la facture<br><br>1. Type de facture : {bill_type}<br>2. Émetteur : {issuer}<br>3. Date d'émission : {issue_date}<br>4. Montant : {amount} |
| Italian | 📄 Analisi della fattura<br><br>1. Tipo di fattura: {bill_type}<br>2. Emittente: {issuer}<br>3. Data di emissione: {issue_date}<br>4. Importo: {amount} |
| Portuguese (Portugal) | 📄 Análise da fatura<br><br>1. Tipo de fatura: {bill_type}<br>2. Emitente: {issuer}<br>3. Data de emissão: {issue_date}<br>4. Montante: {amount} |
| Spanish | 📄 Análisis de la factura<br><br>1. Tipo de factura: {bill_type}<br>2. Emisor: {issuer}<br>3. Fecha de emisión: {issue_date}<br>4. Importe: {amount} |
| Hindi | 📄 बिल विश्लेषण<br><br>1. बिल का प्रकार: {bill_type}<br>2. जारीकर्ता: {issuer}<br>3. जारी करने की तारीख़: {issue_date}<br>4. राशि: {amount} |
| Thai | 📄 ผลการวิเคราะห์บิล<br><br>1. ประเภทบิล: {bill_type}<br>2. ผู้ออกบิล: {issuer}<br>3. วันที่ออกบิล: {issue_date}<br>4. จำนวนเงิน: {amount} |
| Chinese (Simplified) | 📄 账单分析<br><br>1. 账单类型：{bill_type}<br>2. 开具方：{issuer}<br>3. 开具日期：{issue_date}<br>4. 金额：{amount} |

### A8. `confirmation`
Used in: `msg_confirmation`. The word `ok` stays in Latin letters in every language, because it is the keyword the user types. The correction list is read by position, so the field names may be translated.

| Language | Text |
|---|---|
| English | ---<br>Please review the extracted information above.<br>• Reply ok to confirm and save.<br>• Free-text correction: e.g. I want to correct the date to 11/11/2026<br>• Full correction as a list: type; issuer; date; amount |
| Greek | ---<br>Ελέγξτε τις πληροφορίες που εξήχθησαν παραπάνω.<br>• Απαντήστε ok για επιβεβαίωση και αποθήκευση.<br>• Διόρθωση με ελεύθερο κείμενο, π.χ. Θέλω να διορθώσω την ημερομηνία σε 11/11/2026<br>• Πλήρης διόρθωση ως λίστα: τύπος; εκδότης; ημερομηνία; ποσό |
| German | ---<br>Bitte prüfen Sie die oben extrahierten Informationen.<br>• Antworten Sie mit ok, um zu bestätigen und zu speichern.<br>• Korrektur als Freitext, z. B. Ich möchte das Datum auf 11/11/2026 ändern<br>• Vollständige Korrektur als Liste: Art; Aussteller; Datum; Betrag |
| French | ---<br>Veuillez vérifier les informations extraites ci-dessus.<br>• Répondez ok pour confirmer et enregistrer.<br>• Correction en texte libre, par ex. Je veux corriger la date en 11/11/2026<br>• Correction complète sous forme de liste : type; émetteur; date; montant |
| Italian | ---<br>Controlli le informazioni estratte qui sopra.<br>• Risponda ok per confermare e salvare.<br>• Correzione in testo libero, ad es. Voglio correggere la data in 11/11/2026<br>• Correzione completa come elenco: tipo; emittente; data; importo |
| Portuguese (Portugal) | ---<br>Verifique as informações extraídas acima.<br>• Responda ok para confirmar e guardar.<br>• Correção em texto livre, por ex. Quero corrigir a data para 11/11/2026<br>• Correção completa em lista: tipo; emitente; data; montante |
| Spanish | ---<br>Revise la información extraída arriba.<br>• Responda ok para confirmar y guardar.<br>• Corrección en texto libre, p. ej. Quiero corregir la fecha a 11/11/2026<br>• Corrección completa como lista: tipo; emisor; fecha; importe |
| Hindi | ---<br>कृपया ऊपर निकाली गई जानकारी की जाँच करें।<br>• पुष्टि करने और सहेजने के लिए ok लिखकर उत्तर दें।<br>• सामान्य पाठ में सुधार, जैसे: मैं तारीख़ को 11/11/2026 करना चाहता हूँ<br>• सूची के रूप में पूर्ण सुधार: प्रकार; जारीकर्ता; तारीख़; राशि |
| Thai | ---<br>โปรดตรวจสอบข้อมูลที่ดึงออกมาด้านบน<br>• ตอบ ok เพื่อยืนยันและบันทึก<br>• แก้ไขด้วยข้อความอิสระ เช่น ฉันต้องการแก้ไขวันที่เป็น 11/11/2026<br>• แก้ไขทั้งหมดเป็นรายการ: ประเภท; ผู้ออกบิล; วันที่; จำนวนเงิน |
| Chinese (Simplified) | ---<br>请核对上方提取的信息。<br>• 回复 ok 确认并保存。<br>• 自由文本更正，例如：我想把日期改为 11/11/2026<br>• 以列表形式完整更正：类型; 开具方; 日期; 金额 |

### A9. `saved_ok`
Used in: `msg_saved_ok`. CHANGED, please review. It used to name the CSV file; it now names the month (`{month}`, for example 2026-11).

| Language | Text |
|---|---|
| English | ✅ Data saved for {month}<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Greek | ✅ Τα δεδομένα αποθηκεύτηκαν για τον μήνα {month}<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| German | ✅ Daten für {month} gespeichert<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| French | ✅ Données enregistrées pour {month}<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Italian | ✅ Dati salvati per {month}<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Portuguese (Portugal) | ✅ Dados guardados para {month}<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Spanish | ✅ Datos guardados para {month}<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Hindi | ✅ {month} के लिए डेटा सहेजा गया<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Thai | ✅ บันทึกข้อมูลสำหรับ {month} แล้ว<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Chinese (Simplified) | ✅ 已保存 {month} 的数据<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |

### A10. `duplicate`
Used in: `msg_duplicate`. CHANGED, please review. It used to name the CSV file; it now names the month (`{month}`, for example 2026-11).

| Language | Text |
|---|---|
| English | ⚠ This bill already exists for {month} and was not saved again.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Greek | ⚠ Αυτός ο λογαριασμός υπάρχει ήδη για τον μήνα {month} και δεν αποθηκεύτηκε ξανά.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| German | ⚠ Diese Rechnung ist für {month} bereits vorhanden und wurde nicht erneut gespeichert.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| French | ⚠ Cette facture existe déjà pour {month} et n'a pas été enregistrée à nouveau.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Italian | ⚠ Questa fattura è già presente per {month} e non è stata salvata di nuovo.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Portuguese (Portugal) | ⚠ Esta fatura já existe para {month} e não foi guardada novamente.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Spanish | ⚠ Esta factura ya existe para {month} y no se guardó de nuevo.<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Hindi | ⚠ यह बिल {month} के लिए पहले से मौजूद है और दोबारा नहीं सहेजा गया।<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Thai | ⚠ บิลนี้มีอยู่แล้วสำหรับ {month} จึงไม่ได้บันทึกซ้ำ<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |
| Chinese (Simplified) | ⚠ {month} 已存在该账单，未重复保存。<br><br>• {bill_type}, {issuer}, {issue_date}, {amount} |

### A11. `validation_warning`
Used in: `msg_validation_warning`. {problems} is a bullet list built from the validation messages (V1 to V5 below), one `• ` line each.

| Language | Text |
|---|---|
| English | ⚠ The data cannot be saved yet:<br>{problems} |
| Greek | ⚠ Τα δεδομένα δεν μπορούν να αποθηκευτούν ακόμη:<br>{problems} |
| German | ⚠ Die Daten können noch nicht gespeichert werden:<br>{problems} |
| French | ⚠ Les données ne peuvent pas encore être enregistrées :<br>{problems} |
| Italian | ⚠ I dati non possono ancora essere salvati:<br>{problems} |
| Portuguese (Portugal) | ⚠ Os dados ainda não podem ser guardados:<br>{problems} |
| Spanish | ⚠ Los datos aún no se pueden guardar:<br>{problems} |
| Hindi | ⚠ डेटा अभी सहेजा नहीं जा सकता:<br>{problems} |
| Thai | ⚠ ยังไม่สามารถบันทึกข้อมูลได้:<br>{problems} |
| Chinese (Simplified) | ⚠ 数据暂时无法保存：<br>{problems} |

### A12. `v1_date_invalid`
Used in: `validate_bill`. V1

| Language | Text |
|---|---|
| English | Issue date is missing or is not a valid date. |
| Greek | Η ημερομηνία έκδοσης λείπει ή δεν είναι έγκυρη. |
| German | Das Ausstellungsdatum fehlt oder ist kein gültiges Datum. |
| French | La date d'émission est manquante ou invalide. |
| Italian | La data di emissione manca o non è valida. |
| Portuguese (Portugal) | A data de emissão está em falta ou não é válida. |
| Spanish | La fecha de emisión falta o no es válida. |
| Hindi | जारी करने की तारीख़ अनुपस्थित है या मान्य नहीं है। |
| Thai | ไม่มีวันที่ออกบิลหรือวันที่ไม่ถูกต้อง |
| Chinese (Simplified) | 开具日期缺失或不是有效日期。 |

### A13. `v2_date_range`
Used in: `validate_bill`. V2

| Language | Text |
|---|---|
| English | Issue date {date} is outside the accepted period ({from_date} to {to_date}). |
| Greek | Η ημερομηνία έκδοσης {date} είναι εκτός της αποδεκτής περιόδου ({from_date} έως {to_date}). |
| German | Das Ausstellungsdatum {date} liegt außerhalb des zulässigen Zeitraums ({from_date} bis {to_date}). |
| French | La date d'émission {date} est en dehors de la période acceptée ({from_date} à {to_date}). |
| Italian | La data di emissione {date} è al di fuori del periodo accettato (da {from_date} a {to_date}). |
| Portuguese (Portugal) | A data de emissão {date} está fora do período aceite ({from_date} a {to_date}). |
| Spanish | La fecha de emisión {date} está fuera del período aceptado ({from_date} a {to_date}). |
| Hindi | जारी करने की तारीख़ {date} स्वीकार्य अवधि ({from_date} से {to_date}) से बाहर है। |
| Thai | วันที่ออกบิล {date} อยู่นอกช่วงที่ยอมรับ ({from_date} ถึง {to_date}) |
| Chinese (Simplified) | 开具日期 {date} 不在可接受的期间内（{from_date} 至 {to_date}）。 |

### A14. `v3_amount_invalid`
Used in: `validate_bill`. V3

| Language | Text |
|---|---|
| English | Amount is missing or is not a number. |
| Greek | Το ποσό λείπει ή δεν είναι αριθμός. |
| German | Der Betrag fehlt oder ist keine Zahl. |
| French | Le montant est manquant ou n'est pas un nombre. |
| Italian | L'importo manca o non è un numero. |
| Portuguese (Portugal) | O montante está em falta ou não é um número. |
| Spanish | El importe falta o no es un número. |
| Hindi | राशि अनुपस्थित है या संख्या नहीं है। |
| Thai | ไม่มีจำนวนเงินหรือไม่ใช่ตัวเลข |
| Chinese (Simplified) | 金额缺失或不是数字。 |

### A15. `v4_type_invalid`
Used in: `validate_bill`. V4. {types} is the list of translated bill-type names from section B.

| Language | Text |
|---|---|
| English | Bill type must be one of: {types}. |
| Greek | Ο τύπος λογαριασμού πρέπει να είναι ένας από: {types}. |
| German | Die Rechnungsart muss eine der folgenden sein: {types}. |
| French | Le type de facture doit être l'un des suivants : {types}. |
| Italian | Il tipo di fattura deve essere uno tra: {types}. |
| Portuguese (Portugal) | O tipo de fatura tem de ser um dos seguintes: {types}. |
| Spanish | El tipo de factura debe ser uno de los siguientes: {types}. |
| Hindi | बिल का प्रकार इनमें से एक होना चाहिए: {types}। |
| Thai | ประเภทบิลต้องเป็นหนึ่งใน: {types} |
| Chinese (Simplified) | 账单类型必须是以下之一：{types}。 |

### A16. `v5_issuer_long`
Used in: `validate_bill`. V5

| Language | Text |
|---|---|
| English | Issuer is longer than {max} characters. |
| Greek | Ο εκδότης έχει περισσότερους από {max} χαρακτήρες. |
| German | Der Aussteller hat mehr als {max} Zeichen. |
| French | L'émetteur dépasse {max} caractères. |
| Italian | L'emittente supera i {max} caratteri. |
| Portuguese (Portugal) | O emitente tem mais de {max} caracteres. |
| Spanish | El emisor tiene más de {max} caracteres. |
| Hindi | जारीकर्ता का नाम {max} अक्षरों से अधिक है। |
| Thai | ชื่อผู้ออกบิลยาวเกิน {max} ตัวอักษร |
| Chinese (Simplified) | 开具方名称超过 {max} 个字符。 |

### A17. `file_too_large`
Used in: `msg_file_too_large`. 

| Language | Text |
|---|---|
| English | ⚠ The file is too large. Maximum size: {max_mb} MB. |
| Greek | ⚠ Το αρχείο είναι πολύ μεγάλο. Μέγιστο μέγεθος: {max_mb} MB. |
| German | ⚠ Die Datei ist zu groß. Maximale Größe: {max_mb} MB. |
| French | ⚠ Le fichier est trop volumineux. Taille maximale : {max_mb} Mo. |
| Italian | ⚠ Il file è troppo grande. Dimensione massima: {max_mb} MB. |
| Portuguese (Portugal) | ⚠ O ficheiro é demasiado grande. Tamanho máximo: {max_mb} MB. |
| Spanish | ⚠ El archivo es demasiado grande. Tamaño máximo: {max_mb} MB. |
| Hindi | ⚠ फ़ाइल बहुत बड़ी है। अधिकतम आकार: {max_mb} MB। |
| Thai | ⚠ ไฟล์มีขนาดใหญ่เกินไป ขนาดสูงสุด: {max_mb} MB |
| Chinese (Simplified) | ⚠ 文件太大。最大大小：{max_mb} MB。 |

### A18. `too_many_pages`
Used in: `msg_too_many_pages`. 

| Language | Text |
|---|---|
| English | ⚠ The PDF has too many pages. Maximum: {max_pages} pages. |
| Greek | ⚠ Το PDF έχει πάρα πολλές σελίδες. Μέγιστο: {max_pages} σελίδες. |
| German | ⚠ Das PDF hat zu viele Seiten. Maximum: {max_pages} Seiten. |
| French | ⚠ Le PDF comporte trop de pages. Maximum : {max_pages} pages. |
| Italian | ⚠ Il PDF ha troppe pagine. Massimo: {max_pages} pagine. |
| Portuguese (Portugal) | ⚠ O PDF tem demasiadas páginas. Máximo: {max_pages} páginas. |
| Spanish | ⚠ El PDF tiene demasiadas páginas. Máximo: {max_pages} páginas. |
| Hindi | ⚠ PDF में बहुत अधिक पृष्ठ हैं। अधिकतम: {max_pages} पृष्ठ। |
| Thai | ⚠ PDF มีจำนวนหน้ามากเกินไป สูงสุด: {max_pages} หน้า |
| Chinese (Simplified) | ⚠ PDF 页数过多。最多：{max_pages} 页。 |

### A19. `image_too_large`
Used in: `msg_image_too_large`. 

| Language | Text |
|---|---|
| English | ⚠ The image resolution is too large. Please send a smaller image. |
| Greek | ⚠ Η ανάλυση της εικόνας είναι πολύ μεγάλη. Στείλτε μικρότερη εικόνα. |
| German | ⚠ Die Bildauflösung ist zu groß. Bitte senden Sie ein kleineres Bild. |
| French | ⚠ La résolution de l'image est trop élevée. Veuillez envoyer une image plus petite. |
| Italian | ⚠ La risoluzione dell'immagine è troppo elevata. Invii un'immagine più piccola. |
| Portuguese (Portugal) | ⚠ A resolução da imagem é demasiado grande. Envie uma imagem mais pequena. |
| Spanish | ⚠ La resolución de la imagen es demasiado grande. Envíe una imagen más pequeña. |
| Hindi | ⚠ छवि का रिज़ॉल्यूशन बहुत अधिक है। कृपया छोटी छवि भेजें। |
| Thai | ⚠ ความละเอียดของรูปภาพสูงเกินไป โปรดส่งรูปภาพที่เล็กกว่านี้ |
| Chinese (Simplified) | ⚠ 图片分辨率过大。请发送较小的图片。 |

### A20. `ocr_timeout`
Used in: `msg_ocr_timeout`. 

| Language | Text |
|---|---|
| English | ⚠ Analysing the document took too long and was stopped. Please try a smaller file. |
| Greek | ⚠ Η ανάλυση του εγγράφου διήρκεσε πολύ και διακόπηκε. Δοκιμάστε με μικρότερο αρχείο. |
| German | ⚠ Die Analyse des Dokuments hat zu lange gedauert und wurde abgebrochen. Bitte versuchen Sie es mit einer kleineren Datei. |
| French | ⚠ L'analyse du document a pris trop de temps et a été interrompue. Veuillez essayer avec un fichier plus petit. |
| Italian | ⚠ L'analisi del documento ha richiesto troppo tempo ed è stata interrotta. Provi con un file più piccolo. |
| Portuguese (Portugal) | ⚠ A análise do documento demorou demasiado e foi interrompida. Tente com um ficheiro mais pequeno. |
| Spanish | ⚠ El análisis del documento tardó demasiado y se detuvo. Pruebe con un archivo más pequeño. |
| Hindi | ⚠ दस्तावेज़ का विश्लेषण बहुत देर तक चला और रोक दिया गया। कृपया छोटी फ़ाइल आज़माएँ। |
| Thai | ⚠ การวิเคราะห์เอกสารใช้เวลานานเกินไปและถูกหยุด โปรดลองใช้ไฟล์ที่เล็กกว่านี้ |
| Chinese (Simplified) | ⚠ 分析文档耗时过长，已被中止。请尝试较小的文件。 |

### A21. `file_queued`
Used in: `msg_file_queued`. 

| Language | Text |
|---|---|
| English | ⏳ Another file is being processed right now, please wait.<br>Your file {filename} is in the queue (position {position}) and will be analysed after the current bill is confirmed or cancelled.<br>For the current bill: reply ok to save it, send a correction, or use /cancel to discard it. |
| Greek | ⏳ Επεξεργάζεται ήδη άλλο αρχείο, παρακαλώ περιμένετε.<br>Το αρχείο σας {filename} βρίσκεται στην ουρά (θέση {position}) και θα αναλυθεί μετά την επιβεβαίωση ή την ακύρωση του τρέχοντος λογαριασμού.<br>Για τον τρέχοντα λογαριασμό: απαντήστε ok για αποθήκευση, στείλτε διόρθωση ή χρησιμοποιήστε /cancel για απόρριψη. |
| German | ⏳ Eine andere Datei wird gerade verarbeitet, bitte warten.<br>Ihre Datei {filename} steht in der Warteschlange (Position {position}) und wird analysiert, sobald die aktuelle Rechnung bestätigt oder abgebrochen wurde.<br>Für die aktuelle Rechnung: Antworten Sie mit ok zum Speichern, senden Sie eine Korrektur oder verwenden Sie /cancel zum Verwerfen. |
| French | ⏳ Un autre fichier est en cours de traitement, veuillez patienter.<br>Votre fichier {filename} est dans la file d'attente (position {position}) et sera analysé une fois la facture en cours confirmée ou annulée.<br>Pour la facture en cours : répondez ok pour l'enregistrer, envoyez une correction ou utilisez /cancel pour l'abandonner. |
| Italian | ⏳ Un altro file è in elaborazione, attendere prego.<br>Il suo file {filename} è in coda (posizione {position}) e verrà analizzato dopo che la fattura corrente sarà confermata o annullata.<br>Per la fattura corrente: risponda ok per salvarla, invii una correzione oppure usi /cancel per scartarla. |
| Portuguese (Portugal) | ⏳ Outro ficheiro está a ser processado neste momento, por favor aguarde.<br>O seu ficheiro {filename} está na fila (posição {position}) e será analisado depois de a fatura atual ser confirmada ou cancelada.<br>Para a fatura atual: responda ok para a guardar, envie uma correção ou utilize /cancel para a descartar. |
| Spanish | ⏳ Se está procesando otro archivo, por favor espere.<br>Su archivo {filename} está en la cola (posición {position}) y se analizará cuando se confirme o cancele la factura actual.<br>Para la factura actual: responda ok para guardarla, envíe una corrección o use /cancel para descartarla. |
| Hindi | ⏳ अभी दूसरी फ़ाइल संसाधित की जा रही है, कृपया प्रतीक्षा करें।<br>आपकी फ़ाइल {filename} कतार में है (स्थिति {position}) और मौजूदा बिल की पुष्टि या रद्द होने के बाद उसका विश्लेषण किया जाएगा।<br>मौजूदा बिल के लिए: सहेजने हेतु ok लिखें, सुधार भेजें, या हटाने के लिए /cancel का उपयोग करें। |
| Thai | ⏳ กำลังประมวลผลไฟล์อื่นอยู่ โปรดรอสักครู่<br>ไฟล์ {filename} ของคุณอยู่ในคิว (ลำดับที่ {position}) และจะถูกวิเคราะห์หลังจากยืนยันหรือยกเลิกบิลปัจจุบันแล้ว<br>สำหรับบิลปัจจุบัน: ตอบ ok เพื่อบันทึก ส่งการแก้ไข หรือใช้ /cancel เพื่อละทิ้ง |
| Chinese (Simplified) | ⏳ 正在处理另一个文件，请稍候。<br>您的文件 {filename} 已在队列中（第 {position} 位），将在当前账单被确认或取消后进行分析。<br>对于当前账单：回复 ok 保存，发送更正内容，或使用 /cancel 放弃。 |

### A22. `queue_full`
Used in: `msg_queue_full`. 

| Language | Text |
|---|---|
| English | ⚠ The queue is full (maximum {max_files} waiting files). Please finish the current bill first and send this file again later. |
| Greek | ⚠ Η ουρά είναι γεμάτη (μέγιστο {max_files} αρχεία σε αναμονή). Ολοκληρώστε πρώτα τον τρέχοντα λογαριασμό και στείλτε ξανά αυτό το αρχείο αργότερα. |
| German | ⚠ Die Warteschlange ist voll (maximal {max_files} wartende Dateien). Bitte schließen Sie zuerst die aktuelle Rechnung ab und senden Sie diese Datei später erneut. |
| French | ⚠ La file d'attente est pleine (maximum {max_files} fichiers en attente). Veuillez d'abord terminer la facture en cours, puis renvoyer ce fichier plus tard. |
| Italian | ⚠ La coda è piena (massimo {max_files} file in attesa). Completi prima la fattura corrente e invii di nuovo questo file più tardi. |
| Portuguese (Portugal) | ⚠ A fila está cheia (máximo de {max_files} ficheiros em espera). Conclua primeiro a fatura atual e envie este ficheiro novamente mais tarde. |
| Spanish | ⚠ La cola está llena (máximo {max_files} archivos en espera). Termine primero la factura actual y vuelva a enviar este archivo más tarde. |
| Hindi | ⚠ कतार भरी हुई है (अधिकतम {max_files} फ़ाइलें प्रतीक्षा में)। कृपया पहले मौजूदा बिल पूरा करें और यह फ़ाइल बाद में दोबारा भेजें। |
| Thai | ⚠ คิวเต็มแล้ว (รอได้สูงสุด {max_files} ไฟล์) โปรดจัดการบิลปัจจุบันให้เสร็จก่อน แล้วส่งไฟล์นี้อีกครั้งภายหลัง |
| Chinese (Simplified) | ⚠ 队列已满（最多 {max_files} 个等待文件）。请先完成当前账单，稍后再重新发送此文件。 |

### A23. `next_file`
Used in: `msg_next_file`. 

| Language | Text |
|---|---|
| English | ▶ Now processing the next file: {filename} |
| Greek | ▶ Επεξεργασία του επόμενου αρχείου: {filename} |
| German | ▶ Die nächste Datei wird jetzt verarbeitet: {filename} |
| French | ▶ Traitement du fichier suivant : {filename} |
| Italian | ▶ Elaborazione del file successivo: {filename} |
| Portuguese (Portugal) | ▶ A processar o ficheiro seguinte: {filename} |
| Spanish | ▶ Procesando el siguiente archivo: {filename} |
| Hindi | ▶ अब अगली फ़ाइल संसाधित की जा रही है: {filename} |
| Thai | ▶ กำลังประมวลผลไฟล์ถัดไป: {filename} |
| Chinese (Simplified) | ▶ 正在处理下一个文件：{filename} |

### A24. `pending_reminder`
Used in: `msg_pending_reminder`. 

| Language | Text |
|---|---|
| English | ℹ You still have a bill waiting for confirmation. Reply ok to save it, send a correction, or use /cancel to discard it. |
| Greek | ℹ Έχετε ακόμη έναν λογαριασμό που περιμένει επιβεβαίωση. Απαντήστε ok για αποθήκευση, στείλτε διόρθωση ή χρησιμοποιήστε /cancel για απόρριψη. |
| German | ℹ Sie haben noch eine Rechnung, die auf Bestätigung wartet. Antworten Sie mit ok zum Speichern, senden Sie eine Korrektur oder verwenden Sie /cancel zum Verwerfen. |
| French | ℹ Une facture est toujours en attente de confirmation. Répondez ok pour l'enregistrer, envoyez une correction ou utilisez /cancel pour l'abandonner. |
| Italian | ℹ Ha ancora una fattura in attesa di conferma. Risponda ok per salvarla, invii una correzione oppure usi /cancel per scartarla. |
| Portuguese (Portugal) | ℹ Ainda tem uma fatura a aguardar confirmação. Responda ok para a guardar, envie uma correção ou utilize /cancel para a descartar. |
| Spanish | ℹ Todavía tiene una factura pendiente de confirmación. Responda ok para guardarla, envíe una corrección o use /cancel para descartarla. |
| Hindi | ℹ आपका एक बिल अभी भी पुष्टि की प्रतीक्षा में है। सहेजने हेतु ok लिखें, सुधार भेजें, या हटाने के लिए /cancel का उपयोग करें। |
| Thai | ℹ คุณยังมีบิลที่รอการยืนยันอยู่ ตอบ ok เพื่อบันทึก ส่งการแก้ไข หรือใช้ /cancel เพื่อละทิ้ง |
| Chinese (Simplified) | ℹ 您还有一张账单等待确认。回复 ok 保存，发送更正内容，或使用 /cancel 放弃。 |

### A25. `pending_expired`
Used in: `msg_pending_expired`. 

| Language | Text |
|---|---|
| English | ⌛ The previous bill was not confirmed within {hours} hours and was discarded. |
| Greek | ⌛ Ο προηγούμενος λογαριασμός δεν επιβεβαιώθηκε εντός {hours} ωρών και απορρίφθηκε. |
| German | ⌛ Die vorherige Rechnung wurde nicht innerhalb von {hours} Stunden bestätigt und wurde verworfen. |
| French | ⌛ La facture précédente n'a pas été confirmée dans un délai de {hours} heures et a été abandonnée. |
| Italian | ⌛ La fattura precedente non è stata confermata entro {hours} ore ed è stata scartata. |
| Portuguese (Portugal) | ⌛ A fatura anterior não foi confirmada no prazo de {hours} horas e foi descartada. |
| Spanish | ⌛ La factura anterior no se confirmó en {hours} horas y fue descartada. |
| Hindi | ⌛ पिछले बिल की {hours} घंटों के भीतर पुष्टि नहीं हुई, इसलिए उसे हटा दिया गया। |
| Thai | ⌛ บิลก่อนหน้าไม่ได้รับการยืนยันภายใน {hours} ชั่วโมง จึงถูกละทิ้ง |
| Chinese (Simplified) | ⌛ 上一张账单在 {hours} 小时内未被确认，已被丢弃。 |

### A26. `cancelled`
Used in: `msg_cancelled`. 

| Language | Text |
|---|---|
| English | 🗑 The current bill was discarded and not saved. |
| Greek | 🗑 Ο τρέχων λογαριασμός απορρίφθηκε και δεν αποθηκεύτηκε. |
| German | 🗑 Die aktuelle Rechnung wurde verworfen und nicht gespeichert. |
| French | 🗑 La facture en cours a été abandonnée et n'a pas été enregistrée. |
| Italian | 🗑 La fattura corrente è stata scartata e non è stata salvata. |
| Portuguese (Portugal) | 🗑 A fatura atual foi descartada e não foi guardada. |
| Spanish | 🗑 La factura actual fue descartada y no se guardó. |
| Hindi | 🗑 मौजूदा बिल हटा दिया गया और सहेजा नहीं गया। |
| Thai | 🗑 บิลปัจจุบันถูกละทิ้งและไม่ได้บันทึก |
| Chinese (Simplified) | 🗑 当前账单已丢弃，未保存。 |

### A27. `nothing_to_cancel`
Used in: `msg_nothing_to_cancel`. 

| Language | Text |
|---|---|
| English | There is no bill waiting for confirmation. |
| Greek | Δεν υπάρχει λογαριασμός που να περιμένει επιβεβαίωση. |
| German | Es wartet keine Rechnung auf Bestätigung. |
| French | Aucune facture n'est en attente de confirmation. |
| Italian | Nessuna fattura è in attesa di conferma. |
| Portuguese (Portugal) | Não há nenhuma fatura a aguardar confirmação. |
| Spanish | No hay ninguna factura pendiente de confirmación. |
| Hindi | पुष्टि की प्रतीक्षा में कोई बिल नहीं है। |
| Thai | ไม่มีบิลที่รอการยืนยัน |
| Chinese (Simplified) | 没有等待确认的账单。 |

### A28. `welcome`
Used in: `start`. NEW, please review. Sent for /start. Replaces the old `greeting` text (which the LLM translated at runtime and which said "construction" in Greek). The user is the verified admin, because only IDs on the allow-list reach the bot.

| Language | Text |
|---|---|
| English | 👋 Welcome! You have been identified as an active administrator of your apartment building.<br><br>I am the digital assistant for blocks of flats. I can record the bills of your building: send me a bill as a PDF, JPG or PNG file (up to {max_mb} MB, PDFs up to {max_pages} pages) and I will extract the data for you to confirm.<br><br>You can also ask me questions about managing your building. |
| Greek | 👋 Καλώς ήρθατε! Έχετε αναγνωριστεί ως ενεργός διαχειριστής της πολυκατοικίας σας.<br><br>Είμαι ο ψηφιακός βοηθός για πολυκατοικίες. Μπορώ να καταχωρίσω τους λογαριασμούς της πολυκατοικίας σας: στείλτε μου έναν λογαριασμό σε αρχείο PDF, JPG ή PNG (έως {max_mb} MB, τα PDF έως {max_pages} σελίδες) και θα εξάγω τα στοιχεία για να τα επιβεβαιώσετε.<br><br>Μπορείτε επίσης να μου κάνετε ερωτήσεις για τη διαχείριση της πολυκατοικίας σας. |
| German | 👋 Willkommen! Sie wurden als aktiver Hausverwalter Ihres Mehrfamilienhauses erkannt.<br><br>Ich bin der digitale Assistent für Wohnanlagen. Ich kann die Rechnungen Ihres Hauses erfassen: Senden Sie mir eine Rechnung als PDF-, JPG- oder PNG-Datei (bis {max_mb} MB, PDFs bis {max_pages} Seiten), und ich lese die Daten zur Bestätigung für Sie aus.<br><br>Sie können mir auch Fragen zur Verwaltung Ihres Hauses stellen. |
| French | 👋 Bienvenue ! Vous avez été identifié comme administrateur actif de votre immeuble.<br><br>Je suis l'assistant numérique des copropriétés. Je peux enregistrer les factures de votre immeuble : envoyez-moi une facture au format PDF, JPG ou PNG (jusqu'à {max_mb} Mo, PDF jusqu'à {max_pages} pages) et j'en extrairai les données pour que vous les confirmiez.<br><br>Vous pouvez aussi me poser des questions sur la gestion de votre immeuble. |
| Italian | 👋 Benvenuto! È stato riconosciuto come amministratore attivo del suo condominio.<br><br>Sono l'assistente digitale per i condomìni. Posso registrare le fatture del suo condominio: mi invii una fattura in formato PDF, JPG o PNG (fino a {max_mb} MB, PDF fino a {max_pages} pagine) ed estrarrò i dati per la sua conferma.<br><br>Può anche farmi domande sulla gestione del suo condominio. |
| Portuguese (Portugal) | 👋 Bem-vindo! Foi identificado como administrador ativo do seu condomínio.<br><br>Sou o assistente digital para condomínios. Posso registar as faturas do seu condomínio: envie-me uma fatura em PDF, JPG ou PNG (até {max_mb} MB, PDF até {max_pages} páginas) e vou extrair os dados para que os confirme.<br><br>Pode também colocar-me questões sobre a gestão do seu condomínio. |
| Spanish | 👋 ¡Bienvenido! Ha sido identificado como administrador activo de su comunidad de vecinos.<br><br>Soy el asistente digital para comunidades de propietarios. Puedo registrar las facturas de su edificio: envíeme una factura en PDF, JPG o PNG (hasta {max_mb} MB, PDF hasta {max_pages} páginas) y extraeré los datos para que usted los confirme.<br><br>También puede hacerme preguntas sobre la gestión de su edificio. |
| Hindi | 👋 स्वागत है! आपकी पहचान आपकी अपार्टमेंट इमारत के सक्रिय प्रशासक के रूप में हुई है।<br><br>मैं अपार्टमेंट इमारतों के लिए डिजिटल सहायक हूँ। मैं आपकी इमारत के बिल दर्ज कर सकता हूँ: मुझे PDF, JPG या PNG फ़ाइल में बिल भेजें ({max_mb} MB तक, PDF अधिकतम {max_pages} पृष्ठ) और मैं पुष्टि के लिए उसका डेटा निकाल दूँगा।<br><br>आप अपनी इमारत के प्रबंधन के बारे में मुझसे प्रश्न भी पूछ सकते हैं। |
| Thai | 👋 ยินดีต้อนรับ! ระบบยืนยันว่าคุณเป็นผู้ดูแลที่ใช้งานอยู่ของอาคารชุดของคุณ<br><br>ฉันเป็นผู้ช่วยดิจิทัลสำหรับอาคารชุดและอพาร์ตเมนต์ ฉันบันทึกบิลของอาคารให้คุณได้: ส่งบิลเป็นไฟล์ PDF, JPG หรือ PNG (ขนาดไม่เกิน {max_mb} MB, PDF ไม่เกิน {max_pages} หน้า) แล้วฉันจะดึงข้อมูลมาให้คุณยืนยัน<br><br>คุณยังถามคำถามเกี่ยวกับการบริหารจัดการอาคารกับฉันได้ด้วย |
| Chinese (Simplified) | 👋 欢迎！系统已确认您是所在公寓楼的在任管理员。<br><br>我是公寓楼的数字助手。我可以为您登记楼内账单：请以 PDF、JPG 或 PNG 文件发送账单（不超过 {max_mb} MB，PDF 不超过 {max_pages} 页），我会提取数据供您确认。<br><br>您也可以向我咨询公寓楼管理方面的问题。 |

### A29. `upload_instructions`
Used in: `chat reply`. NEW, please review. Sent when the admin says in chat that they want to upload a bill. The numbers come from the real limits (`MAX_FILE_MB`, `MAX_PDF_PAGES`). TIFF and WEBP are still accepted but not mentioned.

| Language | Text |
|---|---|
| English | 📎 Please upload the bill as a PDF, JPG or PNG file, no larger than {max_mb} MB. PDF files can have at most {max_pages} pages. I am waiting for your file. |
| Greek | 📎 Παρακαλώ ανεβάστε το αρχείο σε μορφή PDF, JPG ή PNG, όχι μεγαλύτερο από {max_mb} MB. Τα PDF δεν πρέπει να έχουν πάνω από {max_pages} σελίδες. Περιμένω το αρχείο σας. |
| German | 📎 Bitte laden Sie die Rechnung als PDF-, JPG- oder PNG-Datei hoch, nicht größer als {max_mb} MB. PDF-Dateien dürfen höchstens {max_pages} Seiten haben. Ich warte auf Ihre Datei. |
| French | 📎 Veuillez envoyer la facture au format PDF, JPG ou PNG, d'une taille maximale de {max_mb} Mo. Les fichiers PDF ne doivent pas dépasser {max_pages} pages. J'attends votre fichier. |
| Italian | 📎 Carichi la fattura in formato PDF, JPG o PNG, di dimensione non superiore a {max_mb} MB. I file PDF possono avere al massimo {max_pages} pagine. Attendo il suo file. |
| Portuguese (Portugal) | 📎 Carregue a fatura em PDF, JPG ou PNG, com no máximo {max_mb} MB. Os ficheiros PDF podem ter no máximo {max_pages} páginas. Aguardo o seu ficheiro. |
| Spanish | 📎 Suba la factura en formato PDF, JPG o PNG, de no más de {max_mb} MB. Los archivos PDF pueden tener como máximo {max_pages} páginas. Espero su archivo. |
| Hindi | 📎 कृपया बिल PDF, JPG या PNG फ़ाइल के रूप में अपलोड करें, जो {max_mb} MB से बड़ी न हो। PDF फ़ाइल में अधिकतम {max_pages} पृष्ठ हो सकते हैं। मैं आपकी फ़ाइल की प्रतीक्षा कर रहा हूँ। |
| Thai | 📎 โปรดอัปโหลดบิลเป็นไฟล์ PDF, JPG หรือ PNG ขนาดไม่เกิน {max_mb} MB ไฟล์ PDF มีได้ไม่เกิน {max_pages} หน้า ฉันกำลังรอไฟล์ของคุณ |
| Chinese (Simplified) | 📎 请以 PDF、JPG 或 PNG 文件上传账单，大小不超过 {max_mb} MB。PDF 文件最多 {max_pages} 页。我正在等待您的文件。 |

### A30. `session_reset`
Used in: `reset`. Used for /reset. It was English only before; it is now translated.

| Language | Text |
|---|---|
| English | 🔄 Session reset. Send a message to start fresh. |
| Greek | 🔄 Η συνεδρία επαναφέρθηκε. Στείλτε ένα μήνυμα για να ξεκινήσετε από την αρχή. |
| German | 🔄 Sitzung zurückgesetzt. Senden Sie eine Nachricht, um neu zu beginnen. |
| French | 🔄 Session réinitialisée. Envoyez un message pour recommencer. |
| Italian | 🔄 Sessione reimpostata. Invii un messaggio per ricominciare. |
| Portuguese (Portugal) | 🔄 Sessão reposta. Envie uma mensagem para recomeçar. |
| Spanish | 🔄 Sesión restablecida. Envíe un mensaje para empezar de nuevo. |
| Hindi | 🔄 सत्र रीसेट हो गया। नए सिरे से शुरू करने के लिए एक संदेश भेजें। |
| Thai | 🔄 รีเซ็ตเซสชันแล้ว ส่งข้อความเพื่อเริ่มใหม่ |
| Chinese (Simplified) | 🔄 会话已重置。发送一条消息即可重新开始。 |

### A31. `unavailable`
Used in: `UNAVAILABLE_TEXT`. Sent when the LLM is down, in the user's stored language (the bilingual Greek and English text is used if no language is stored yet).

| Language | Text |
|---|---|
| English | ⚠ The assistant is temporarily unavailable. Please try again later. |
| Greek | ⚠ Ο βοηθός δεν είναι διαθέσιμος αυτή τη στιγμή. Δοκιμάστε ξανά αργότερα. |
| German | ⚠ Der Assistent ist vorübergehend nicht verfügbar. Bitte versuchen Sie es später erneut. |
| French | ⚠ L'assistant est temporairement indisponible. Veuillez réessayer plus tard. |
| Italian | ⚠ L'assistente è temporaneamente non disponibile. Riprovi più tardi. |
| Portuguese (Portugal) | ⚠ O assistente está temporariamente indisponível. Tente novamente mais tarde. |
| Spanish | ⚠ El asistente no está disponible temporalmente. Inténtelo de nuevo más tarde. |
| Hindi | ⚠ सहायक अस्थायी रूप से उपलब्ध नहीं है। कृपया बाद में पुनः प्रयास करें। |
| Thai | ⚠ ผู้ช่วยไม่พร้อมใช้งานชั่วคราว โปรดลองอีกครั้งภายหลัง |
| Chinese (Simplified) | ⚠ 助手暂时不可用。请稍后再试。 |

### A32. `manual_entry_instructions`
Used in: `chat_reply`. NEW, please review. Sent when the administrator asks whether a bill can be typed in the chat instead of sent as a file. The two formats shown must work when copied, so the field labels are the ones from `bill_summary` (A7) and the bill type names are the ones from section B. `ok` stays in Latin letters.

| Language | Text |
|---|---|
| English | ✍ Yes, you can type a bill here without a file. Send it in one message, in either of these ways:<br>• type; issuer; date; amount, for example:<br>water; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• or on four lines, for example:<br>Bill type: water<br>Issuer: ΕΥΔΑΠ<br>Issue date: 2026-11-22<br>Amount: 25,00<br>I will show you what I understood, and you confirm it with ok. |
| Greek | ✍ Ναι, μπορείτε να καταχωρίσετε έναν λογαριασμό γράφοντάς τον εδώ, χωρίς αρχείο. Στείλτε τον σε ένα μήνυμα με έναν από τους δύο τρόπους:<br>• τύπος; εκδότης; ημερομηνία; ποσό, για παράδειγμα:<br>νερό; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• ή σε τέσσερις γραμμές, για παράδειγμα:<br>Τύπος λογαριασμού: νερό<br>Εκδότης: ΕΥΔΑΠ<br>Ημερομηνία έκδοσης: 2026-11-22<br>Ποσό: 25,00<br>Θα σας δείξω τι κατάλαβα και θα το επιβεβαιώσετε με ok. |
| German | ✍ Ja, Sie können eine Rechnung hier ohne Datei eingeben. Senden Sie sie in einer Nachricht, auf eine dieser beiden Arten:<br>• Art; Aussteller; Datum; Betrag, zum Beispiel:<br>Wasser; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• oder in vier Zeilen, zum Beispiel:<br>Rechnungsart: Wasser<br>Aussteller: ΕΥΔΑΠ<br>Ausstellungsdatum: 2026-11-22<br>Betrag: 25,00<br>Ich zeige Ihnen, was ich verstanden habe, und Sie bestätigen es mit ok. |
| French | ✍ Oui, vous pouvez saisir une facture ici sans fichier. Envoyez-la en un seul message, de l'une de ces deux façons :<br>• type; émetteur; date; montant, par exemple :<br>eau; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• ou sur quatre lignes, par exemple :<br>Type de facture : eau<br>Émetteur : ΕΥΔΑΠ<br>Date d'émission : 2026-11-22<br>Montant : 25,00<br>Je vous montrerai ce que j'ai compris, et vous le confirmerez avec ok. |
| Italian | ✍ Sì, può inserire una fattura qui senza file. La invii in un solo messaggio, in uno di questi due modi:<br>• tipo; emittente; data; importo, ad esempio:<br>acqua; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• oppure su quattro righe, ad esempio:<br>Tipo di fattura: acqua<br>Emittente: ΕΥΔΑΠ<br>Data di emissione: 2026-11-22<br>Importo: 25,00<br>Le mostrerò ciò che ho capito e potrà confermarlo con ok. |
| Portuguese (Portugal) | ✍ Sim, pode registar uma fatura aqui sem ficheiro. Envie-a numa só mensagem, de uma destas duas formas:<br>• tipo; emitente; data; montante, por exemplo:<br>água; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• ou em quatro linhas, por exemplo:<br>Tipo de fatura: água<br>Emitente: ΕΥΔΑΠ<br>Data de emissão: 2026-11-22<br>Montante: 25,00<br>Mostro-lhe o que percebi e confirma com ok. |
| Spanish | ✍ Sí, puede introducir una factura aquí sin archivo. Envíela en un solo mensaje, de una de estas dos formas:<br>• tipo; emisor; fecha; importe, por ejemplo:<br>agua; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• o en cuatro líneas, por ejemplo:<br>Tipo de factura: agua<br>Emisor: ΕΥΔΑΠ<br>Fecha de emisión: 2026-11-22<br>Importe: 25,00<br>Le mostraré lo que he entendido y usted lo confirma con ok. |
| Hindi | ✍ हाँ, आप बिना फ़ाइल के यहीं बिल दर्ज कर सकते हैं। इसे एक ही संदेश में इन दो तरीकों में से किसी एक से भेजें:<br>• प्रकार; जारीकर्ता; तारीख़; राशि, उदाहरण:<br>पानी; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• या चार पंक्तियों में, उदाहरण:<br>बिल का प्रकार: पानी<br>जारीकर्ता: ΕΥΔΑΠ<br>जारी करने की तारीख़: 2026-11-22<br>राशि: 25,00<br>मैं दिखाऊँगा कि मैंने क्या समझा, और आप ok लिखकर पुष्टि करें। |
| Thai | ✍ ได้ คุณพิมพ์บิลที่นี่ได้โดยไม่ต้องส่งไฟล์ ส่งในข้อความเดียวด้วยวิธีใดวิธีหนึ่งต่อไปนี้:<br>• ประเภท; ผู้ออกบิล; วันที่; จำนวนเงิน เช่น:<br>น้ำประปา; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• หรือเป็นสี่บรรทัด เช่น:<br>ประเภทบิล: น้ำประปา<br>ผู้ออกบิล: ΕΥΔΑΠ<br>วันที่ออกบิล: 2026-11-22<br>จำนวนเงิน: 25,00<br>ฉันจะแสดงสิ่งที่เข้าใจให้ดู แล้วคุณยืนยันด้วย ok |
| Chinese (Simplified) | ✍ 可以，您无需文件，直接在这里输入账单即可。请用以下两种方式之一，在一条消息中发送：<br>• 类型; 开具方; 日期; 金额，例如：<br>水费; ΕΥΔΑΠ; 2026-11-22; 25,00<br>• 或分成四行，例如：<br>账单类型：水费<br>开具方：ΕΥΔΑΠ<br>开具日期：2026-11-22<br>金额：25,00<br>我会向您展示我理解的内容，您回复 ok 确认。 |

### A33. `database_unavailable`
Used in: `handlers`. Sent instead of 'saved' when the database cannot be reached; the bill stays pending. NEW, please review.

| Language | Text |
|---|---|
| English | ⚠ The database is not available right now, so the bill was not saved. It is still waiting for your confirmation: reply ok to try again, or use /cancel to discard it. |
| Greek | ⚠ Η βάση δεδομένων δεν είναι διαθέσιμη αυτή τη στιγμή, οπότε ο λογαριασμός δεν αποθηκεύτηκε. Περιμένει ακόμη την επιβεβαίωσή σας: απαντήστε ok για να δοκιμάσετε ξανά ή χρησιμοποιήστε /cancel για απόρριψη. |
| German | ⚠ Die Datenbank ist im Moment nicht erreichbar, daher wurde die Rechnung nicht gespeichert. Sie wartet weiter auf Ihre Bestätigung: Antworten Sie mit ok, um es erneut zu versuchen, oder verwenden Sie /cancel zum Verwerfen. |
| French | ⚠ La base de données n'est pas disponible pour le moment, la facture n'a donc pas été enregistrée. Elle attend toujours votre confirmation : répondez ok pour réessayer ou utilisez /cancel pour l'abandonner. |
| Italian | ⚠ Il database non è disponibile al momento, quindi la fattura non è stata salvata. È ancora in attesa della sua conferma: risponda ok per riprovare oppure usi /cancel per scartarla. |
| Portuguese (Portugal) | ⚠ A base de dados não está disponível neste momento, por isso a fatura não foi guardada. Continua a aguardar a sua confirmação: responda ok para tentar novamente ou utilize /cancel para a descartar. |
| Spanish | ⚠ La base de datos no está disponible en este momento, por lo que la factura no se guardó. Sigue esperando su confirmación: responda ok para intentarlo de nuevo o use /cancel para descartarla. |
| Hindi | ⚠ डेटाबेस अभी उपलब्ध नहीं है, इसलिए बिल सहेजा नहीं गया। वह अभी भी आपकी पुष्टि की प्रतीक्षा में है: दोबारा प्रयास करने के लिए ok लिखें, या हटाने के लिए /cancel का उपयोग करें। |
| Thai | ⚠ ขณะนี้ฐานข้อมูลไม่พร้อมใช้งาน จึงยังไม่ได้บันทึกบิล บิลยังรอการยืนยันจากคุณอยู่: ตอบ ok เพื่อลองอีกครั้ง หรือใช้ /cancel เพื่อละทิ้ง |
| Chinese (Simplified) | ⚠ 数据库目前不可用，因此账单尚未保存。它仍在等待您的确认：回复 ok 重试，或使用 /cancel 放弃。 |

### A34. `query_failed`
Used in: `handlers`. Sent when a question cannot be answered because the database cannot be reached. NEW, please review.

| Language | Text |
|---|---|
| English | ⚠ The database is not available right now, so I cannot look up the bills. Please try again later. |
| Greek | ⚠ Η βάση δεδομένων δεν είναι διαθέσιμη αυτή τη στιγμή, οπότε δεν μπορώ να αναζητήσω τους λογαριασμούς. Δοκιμάστε ξανά αργότερα. |
| German | ⚠ Die Datenbank ist im Moment nicht erreichbar, daher kann ich die Rechnungen nicht abrufen. Bitte versuchen Sie es später erneut. |
| French | ⚠ La base de données n'est pas disponible pour le moment, je ne peux donc pas consulter les factures. Veuillez réessayer plus tard. |
| Italian | ⚠ Il database non è disponibile al momento, quindi non posso consultare le fatture. Riprovi più tardi. |
| Portuguese (Portugal) | ⚠ A base de dados não está disponível neste momento, por isso não posso consultar as faturas. Tente novamente mais tarde. |
| Spanish | ⚠ La base de datos no está disponible en este momento, por lo que no puedo consultar las facturas. Inténtelo de nuevo más tarde. |
| Hindi | ⚠ डेटाबेस अभी उपलब्ध नहीं है, इसलिए मैं बिल नहीं देख सकता। कृपया बाद में पुनः प्रयास करें। |
| Thai | ⚠ ขณะนี้ฐานข้อมูลไม่พร้อมใช้งาน จึงไม่สามารถค้นหาบิลได้ โปรดลองอีกครั้งภายหลัง |
| Chinese (Simplified) | ⚠ 数据库目前不可用，因此我无法查询账单。请稍后再试。 |

### A35. `query_not_understood`
Used in: `handlers`. Sent when the model's data request is invalid or has no month. NEW, please review.

| Language | Text |
|---|---|
| English | ⚠ I could not tell which month or which bills you mean. Please ask again with a month, for example: What are the bills of September? |
| Greek | ⚠ Δεν κατάλαβα ποιον μήνα ή ποιους λογαριασμούς εννοείτε. Ρωτήστε ξανά αναφέροντας μήνα, για παράδειγμα: Ποιοι είναι οι λογαριασμοί του Σεπτεμβρίου; |
| German | ⚠ Ich konnte nicht erkennen, welchen Monat oder welche Rechnungen Sie meinen. Bitte fragen Sie erneut mit einem Monat, zum Beispiel: Welche Rechnungen gibt es für September? |
| French | ⚠ Je n'ai pas compris de quel mois ou de quelles factures il s'agit. Veuillez reformuler avec un mois, par exemple : Quelles sont les factures de septembre ? |
| Italian | ⚠ Non ho capito di quale mese o di quali fatture si tratti. Riformuli la domanda indicando un mese, ad esempio: Quali sono le fatture di settembre? |
| Portuguese (Portugal) | ⚠ Não percebi a que mês ou a que faturas se refere. Volte a perguntar indicando um mês, por exemplo: Quais são as faturas de setembro? |
| Spanish | ⚠ No he entendido a qué mes o a qué facturas se refiere. Vuelva a preguntar indicando un mes, por ejemplo: ¿Cuáles son las facturas de septiembre? |
| Hindi | ⚠ मैं समझ नहीं पाया कि आप किस महीने या किन बिलों की बात कर रहे हैं। कृपया महीने के साथ दोबारा पूछें, उदाहरण: सितंबर के बिल कौन से हैं? |
| Thai | ⚠ ฉันไม่เข้าใจว่าคุณหมายถึงเดือนใดหรือบิลใด โปรดถามอีกครั้งโดยระบุเดือน เช่น: บิลของเดือนกันยายนมีอะไรบ้าง |
| Chinese (Simplified) | ⚠ 我无法确定您指的是哪个月份或哪些账单。请带上月份再问一次，例如：九月的账单有哪些？ |

### A36. `query_bills_title`
Used in: `msg_query_result`. Title of a list of bills. `{month}` is YYYY-MM; `{filter}` is empty or ` (water)` with the translated bill type name. NEW, please review.

| Language | Text |
|---|---|
| English | 📋 Bills for {month}{filter} |
| Greek | 📋 Λογαριασμοί για {month}{filter} |
| German | 📋 Rechnungen für {month}{filter} |
| French | 📋 Factures pour {month}{filter} |
| Italian | 📋 Fatture per {month}{filter} |
| Portuguese (Portugal) | 📋 Faturas para {month}{filter} |
| Spanish | 📋 Facturas de {month}{filter} |
| Hindi | 📋 {month} के बिल{filter} |
| Thai | 📋 บิลของ {month}{filter} |
| Chinese (Simplified) | 📋 {month} 的账单{filter} |

### A37. `query_total_title`
Used in: `msg_query_result`. Answer to a 'total' question. NEW, please review.

| Language | Text |
|---|---|
| English | 💶 Total for {month}{filter}: {total} €<br>Number of bills: {count} |
| Greek | 💶 Σύνολο για {month}{filter}: {total} €<br>Αριθμός λογαριασμών: {count} |
| German | 💶 Summe für {month}{filter}: {total} €<br>Anzahl der Rechnungen: {count} |
| French | 💶 Total pour {month}{filter} : {total} €<br>Nombre de factures : {count} |
| Italian | 💶 Totale per {month}{filter}: {total} €<br>Numero di fatture: {count} |
| Portuguese (Portugal) | 💶 Total para {month}{filter}: {total} €<br>Número de faturas: {count} |
| Spanish | 💶 Total de {month}{filter}: {total} €<br>Número de facturas: {count} |
| Hindi | 💶 {month}{filter} का कुल: {total} €<br>बिलों की संख्या: {count} |
| Thai | 💶 ยอดรวมของ {month}{filter}: {total} €<br>จำนวนบิล: {count} |
| Chinese (Simplified) | 💶 {month}{filter} 的合计：{total} €<br>账单数量：{count} |

### A38. `query_count_line`
Used in: `msg_query_result`. Last line under a list of bills. NEW, please review.

| Language | Text |
|---|---|
| English | Number of bills: {count}, total: {total} € |
| Greek | Αριθμός λογαριασμών: {count}, σύνολο: {total} € |
| German | Anzahl der Rechnungen: {count}, Summe: {total} € |
| French | Nombre de factures : {count}, total : {total} € |
| Italian | Numero di fatture: {count}, totale: {total} € |
| Portuguese (Portugal) | Número de faturas: {count}, total: {total} € |
| Spanish | Número de facturas: {count}, total: {total} € |
| Hindi | बिलों की संख्या: {count}, कुल: {total} € |
| Thai | จำนวนบิล: {count}, ยอดรวม: {total} € |
| Chinese (Simplified) | 账单数量：{count}，合计：{total} € |

### A39. `query_no_bills`
Used in: `msg_query_result`. Nothing found for the month. NEW, please review.

| Language | Text |
|---|---|
| English | No bills found for {month}{filter}. |
| Greek | Δεν βρέθηκαν λογαριασμοί για {month}{filter}. |
| German | Keine Rechnungen für {month}{filter} gefunden. |
| French | Aucune facture trouvée pour {month}{filter}. |
| Italian | Nessuna fattura trovata per {month}{filter}. |
| Portuguese (Portugal) | Não foram encontradas faturas para {month}{filter}. |
| Spanish | No se encontraron facturas de {month}{filter}. |
| Hindi | {month}{filter} के लिए कोई बिल नहीं मिला। |
| Thai | ไม่พบบิลของ {month}{filter} |
| Chinese (Simplified) | 未找到 {month}{filter} 的账单。 |

### A40. `query_truncated`
Used in: `msg_query_result`. The list is cut to fit one Telegram message. NEW, please review.

| Language | Text |
|---|---|
| English | … and {more} more are not shown. |
| Greek | … και άλλοι {more} δεν εμφανίζονται. |
| German | … und {more} weitere werden nicht angezeigt. |
| French | … et {more} autres ne sont pas affichées. |
| Italian | … e altre {more} non sono mostrate. |
| Portuguese (Portugal) | … e mais {more} não são apresentadas. |
| Spanish | … y {more} más no se muestran. |
| Hindi | … और {more} और नहीं दिखाए गए हैं। |
| Thai | … และอีก {more} รายการไม่ได้แสดง |
| Chinese (Simplified) | …… 另有 {more} 条未显示。 |

### A41. `query_admin_title`
Used in: `msg_query_result`. Question about the current administrator. NEW, please review.
| Language | Text |
|---|---|
| English | 👤 The current administrator of the building: |
| Greek | 👤 Ο τρέχων διαχειριστής της πολυκατοικίας: |
| German | 👤 Der aktuelle Verwalter des Gebäudes: |
| French | 👤 L'administrateur actuel de l'immeuble : |
| Italian | 👤 L'amministratore attuale del condominio: |
| Portuguese (Portugal) | 👤 O administrador atual do condomínio: |
| Spanish | 👤 El administrador actual del edificio: |
| Hindi | 👤 भवन के वर्तमान प्रशासक: |
| Thai | 👤 ผู้ดูแลอาคารคนปัจจุบัน: |
| Chinese (Simplified) | 👤 本楼现任管理员： |
### A42. `query_admins_title`
Used in: `msg_query_result`. Same, when more than one administrator is active. NEW, please review.
| Language | Text |
|---|---|
| English | 👤 The current administrators of the building: |
| Greek | 👤 Οι τρέχοντες διαχειριστές της πολυκατοικίας: |
| German | 👤 Die aktuellen Verwalter des Gebäudes: |
| French | 👤 Les administrateurs actuels de l'immeuble : |
| Italian | 👤 Gli amministratori attuali del condominio: |
| Portuguese (Portugal) | 👤 Os administradores atuais do condomínio: |
| Spanish | 👤 Los administradores actuales del edificio: |
| Hindi | 👤 भवन के वर्तमान प्रशासक: |
| Thai | 👤 ผู้ดูแลอาคารปัจจุบัน: |
| Chinese (Simplified) | 👤 本楼现任管理员： |
### A43. `query_no_admins`
Used in: `msg_query_result`. Nobody is marked active in the administrators table. NEW, please review.
| Language | Text |
|---|---|
| English | No active administrator is recorded. |
| Greek | Δεν είναι καταγεγραμμένος κανένας ενεργός διαχειριστής. |
| German | Es ist kein aktiver Verwalter erfasst. |
| French | Aucun administrateur actif n'est enregistré. |
| Italian | Nessun amministratore attivo è registrato. |
| Portuguese (Portugal) | Não está registado nenhum administrador ativo. |
| Spanish | No hay ningún administrador activo registrado. |
| Hindi | कोई सक्रिय प्रशासक दर्ज नहीं है। |
| Thai | ไม่มีผู้ดูแลที่ใช้งานอยู่ในระบบ |
| Chinese (Simplified) | 未记录任何在任管理员。 |
## B. Bill type names

| Stored value | English | Greek | German | French | Italian | Portuguese (Portugal) | Spanish | Hindi | Thai | Chinese (Simplified) |
|---|---|---|---|---|---|---|---|---|---|---|
| `electricity` | electricity | ηλεκτρισμός | Strom | électricité | elettricità | eletricidade | electricidad | बिजली | ไฟฟ้า | 电费 |
| `water` | water | νερό | Wasser | eau | acqua | água | agua | पानी | น้ำประปา | 水费 |
| `gas` | gas | φυσικό αέριο | Gas | gaz | gas | gás | gas | गैस | ก๊าซ | 燃气费 |
| `petrol` | petrol | καύσιμα | Benzin | essence | benzina | gasolina | gasolina | पेट्रोल | น้ำมัน | 汽油 |
| `maintenance` | maintenance | συντήρηση | Wartung | entretien | manutenzione | manutenção | mantenimiento | रखरखाव | การบำรุงรักษา | 维护 |
| `insurance` | insurance | ασφάλιση | Versicherung | assurance | assicurazione | seguro | seguro | बीमा | ประกันภัย | 保险 |
| `cleaning` | cleaning | καθαριότητα | Reinigung | nettoyage | pulizia | limpeza | limpieza | सफ़ाई | การทำความสะอาด | 清洁 |
| `elevator` | elevator | ανελκυστήρας | Aufzug | ascenseur | ascensore | elevador | ascensor | लिफ़्ट | ลิฟต์ | 电梯 |
| `other` | other | άλλο | Sonstiges | autre | altro | outro | otro | अन्य | อื่น ๆ | 其他 |

## C. Notes for the implementation (not part of the review)

- Section A messages with `{bill_type}` would show the translated name from section B.
- The validation messages V1 to V5 are English sentences in the code today. They would become keys in the table.
- Chat answers from the assistant itself (free conversation) stay LLM generated and are not part of this table.
- The "unsupported language" reply inside the system prompt is not part of this table either.
