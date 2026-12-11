# MedGemma 2 trong nhãn khoa: đánh giá chẩn đoán hình ảnh và suy luận lâm sàng so với các mô hình đa dụng và hệ thống truy xuất tri thức y khoa (MED-RAG)

**Bản thảo v1 — 10/12/2026 (chưa gửi phản biện, chưa nộp tạp chí) — cập nhật nhánh F ngày 11/12/2026 (chạy bổ sung 40 ca text, nay đủ 135 ca)**

Tác giả: Ngô Hữu Thế và cộng sự
Ngôn ngữ: tiếng Việt. Định dạng: IMRaD.

> **Lưu ý về tình trạng bản thảo:** Đây là bản thảo v1 viết từ dữ liệu thực nghiệm đã chạy xong (8 nhánh, xem Bảng 1). Mọi con số trong bản thảo đều được tính lại trực tiếp từ các file kết quả đã chấm điểm (scored CSV) của từng nhánh. Các khẳng định bên ngoài dữ liệu của nghiên cứu được ghi rõ nguồn hoặc đánh dấu "cần kiểm chứng trước khi nộp". **Cập nhật 11/12/2026:** nhánh F (Gemini 4 Neon High) ban đầu chỉ chạy 95 ca ảnh vì lý do quota, đã chạy bổ sung 40 ca text tối 11/12/2026 và nay đủ 135 ca (126/135, 93,3%) — xem §2.6.

---

## Tóm tắt

**Mục tiêu.** Đánh giá khả năng chẩn đoán hình ảnh nhãn khoa và suy luận lâm sàng của MedGemma 2 (E4B và 26B) trên một bộ test nhãn khoa đóng băng gồm 135 ca, và kiểm tra hai giả thuyết: (1) truy xuất tri thức y khoa (RAG) có giúp mô hình y khoa trả lời tốt hơn không; (2) mô hình y khoa chuyên biệt có hơn mô hình đa dụng hiện tại không.

**Phương pháp.** Bộ test 135 ca (95 ca ảnh — OCT 35, loét giác mạc 22, ảnh đáy mắt 25, thị trường 13 — và 40 ca text: 30 trắc nghiệm, 10 tình huống lâm sàng), ảnh được tải một lần và đóng băng bằng SHA-256 để mọi mô hình chạy trên cùng một tập dữ liệu. Tám nhánh chạy trên cùng 135 ca: (A) MedGemma 2 E4B zero-shot; (26B) MedGemma 2 26B zero-shot qua llama.cpp với offload chuyên gia lên CPU; (B) E4B + MED-RAG; (B0) E4B mô tả ảnh rồi chẩn đoán, không truy xuất; (C) DeepSeek + MED-RAG; (D) DeepSeek thuần; (E) Gemini 4 Hydrogen High; (F) Gemini 4 Neon High. Chấm điểm ở mức chẩn đoán, so sánh cặp bằng kiểm định McNemar chính xác, kèm phân tích độ nhạy bệnh lý, độ đặc hiệu với ảnh bình thường, độ trễ và cờ an toàn (đặc biệt là khuyến nghị corticosteroid sai trong viêm hắc mạc trung tâm thanh dịch và thoái hóa hoàng điểm ướt).

**Kết quả.** E4B đạt 67/135 (49,6%); 26B đạt 82/135 (60,7%), hơn E4B có ý nghĩa (19 ca hơn / 4 ca kém, p = 0,0026; chênh lệch +11,1 điểm phần trăm, KTC 95% +4,4/+17,8). Truy xuất **không giúp** cả hai mô hình: E4B + MED-RAG 60/135 so với E4B mô tả-rồi-chẩn đoán 68/135 (3 hơn / 11 kém, p = 0,057) và so với E4B zero-shot 67/135 (p = 0,19); DeepSeek + MED-RAG 86/135 so với DeepSeek thuần 81/135 (5 hơn / 10 kém, p = 0,30). Lợi thế của nhánh DeepSeek + MED-RAG so với E4B là **hiệu ứng mô hình, không phải hiệu ứng truy xuất**. Hai mô hình đa dụng bỏ xa mọi mô hình y khoa: Hydrogen 124/135 (91,9%) và Neon 126/135 (93,3%); Neon và Hydrogen không khác nhau có ý nghĩa (6 hơn / 4 kém, p = 0,75). Độ nhạy với bệnh lý trên ảnh tăng dần theo sức mạnh mô hình: E4B 11/75 (14,7%) → 26B 25/75 (33,3%) → DeepSeek + MED-RAG 34/75 (45,3%) → Hydrogen 64/75 (85,3%) → Neon 66/75 (88,0%). Lỗi an toàn nghiêm trọng nhất (đề nghị corticosteroid trong viêm hắc mạc trung tâm thanh dịch, và chẩn đoán nhầm thoái hóa hoàng điểm ướt thành viêm hắc mạc trung tâm thanh dịch kèm đề nghị steroid) xuất hiện ở E4B và 26B, nhưng không xuất hiện ở các nhánh DeepSeek, Hydrogen, Neon và E4B + MED-RAG.

**Kết luận.** **Trên bộ test này, MedGemma 2 — kể cả bản 26B — kém xa các mô hình đa dụng hiện tại, và truy xuất tri thức y khoa không cải thiện chẩn đoán hình ảnh nhãn khoa cho cả mô hình yếu lẫn mô hình mạnh.** Thiên lệch "bình thường" (gọi bệnh lý thành bình thường) là khiếm khuyết chính của các mô hình y khoa, trong khi nhầm lẫn nấm ↔ vi khuẩn ở loét giác mạc là lớp lỗi khó nhất còn lại ngay cả với mô hình mạnh nhất. Kết quả ủng hộ việc đánh giá độc lập các mô hình y khoa chuyên biệt trước khi đưa vào thực hành, thay vì giả định "chuyên biệt y khoa" đồng nghĩa với chính xác hơn.

**Từ khóa:** MedGemma 2; mô hình ngôn ngữ-vision y khoa; nhãn khoa; đánh giá mô hình; truy xuất tăng cường sinh (RAG); Gemini; độ nhạy chẩn đoán.

---

## 1. Đặt vấn đề

Các mô hình ngôn ngữ-vision y khoa (medical vision-language model) được kỳ vọng hỗ trợ bác sĩ đọc ảnh nhãn khoa — OCT, ảnh đáy mắt, thị trường, ảnh khe sáng giác mạc — và suy luận chẩn đoán, điều trị. MedGemma 2, phát hành ngày 03/12/2026 và xây dựng trên Gemma 4, là mô hình y khoa mã nguồn mở mới nhất của Google, với hai kích cỡ: E4B (khoảng 4,5 tỉ tham số hiệu dụng) và 26B (kiến trúc hỗn hợp chuyên gia — Mixture-of-Experts — 25,2 tỉ tham số, 3,8 tỉ tham số hoạt động mỗi token). Theo công bố tự báo cáo của Google, E4B đạt MedQA 82,3%, MedMCQA 63,8%, PubMedQA 78,6%, và 26B đạt MedAgentBench 86,3% so với 53,3% của E4B (xem Tài liệu tham khảo — các con số này là tự báo cáo của nhà phát triển, chưa có kiểm chứng độc lập tại thời điểm nghiên cứu). **Tính đến ngày bắt đầu nghiên cứu (04/12/2026), chưa có đánh giá độc lập nào về MedGemma 2 trong nhãn khoa.**

Ba câu hỏi lâm sàng và phương pháp luận thúc đẩy nghiên cứu này:

1. **MedGemma 2 chẩn đoán hình ảnh nhãn khoa tốt đến đâu** so với kiến thức text y khoa của chính nó (trắc nghiệm và tình huống lâm sàng)?
2. **Truy xuất tri thức y khoa (RAG) có giúp mô hình trả lời tốt hơn không?** Hệ thống MED-RAG của nhóm (cơ sở tri thức sách giáo khoa y khoa, truy xuất lai dày–thưa trên Qdrant) là một phép thử tự nhiên cho câu hỏi này.
3. **"Chuyên biệt y khoa" có đồng nghĩa với chính xác hơn không?** So sánh MedGemma 2 với các mô hình đa dụng hiện tại (DeepSeek, Gemini 4) trên cùng một bộ test là cách trực tiếp nhất để trả lời.

Chúng tôi thiết kế nghiên cứu như một thí nghiệm so sánh cặp trên một bộ test đóng băng duy nhất, với đăng ký trước (pre-registration) cho từng nhánh truy xuất, để mọi khác biệt quan sát được đều quy được về mô hình hoặc về truy xuất — không phải về dữ liệu đầu vào thay đổi giữa các lần chạy.

## 2. Đối tượng và phương pháp

### 2.1. Bộ test: 135 ca nhãn khoa đóng băng

Bộ test gồm 135 ca: **95 ca ảnh** (OCT 35, loét giác mạc chụp khe sáng 22, ảnh đáy mắt 25, thị trường Humphrey 13) và **40 ca text** (30 câu trắc nghiệm tự soạn theo vignette lâm sàng, 10 tình huống lâm sàng viết tay cần chẩn đoán + xử trí đầu tay). Phân tầng theo bệnh trong Phụ lục A. Đáp án đúng (ground truth) được xác định từ nguồn ảnh gốc (chẩn đoán đã công bố kèm ảnh) đối với ca ảnh, và từ đáp án soạn sẵn đối với ca text.

**Đóng băng dữ liệu (frozen dataset).** Lần chạy E4B đầu tiên trên Kaggle (05/12/2026) mất 13/135 ca do ảnh tải trực tiếp từ Wikimedia bị chặn 429 tại thời điểm chạy — mỗi lần chạy mất một tập ảnh khác nhau, khiến so sánh giữa các mô hình không công bằng. Vì vậy toàn bộ 95 ảnh được tải một lần, kiểm tra bằng SHA-256 và PIL, lưu nguyên byte gốc (không resize, không nén lại) và đóng gói thành tập dữ liệu Kaggle riêng (`ngohuuthe/medgemma2-phase2-images`, bản v3, 39,2 MB; SHA-256 của file zip `57beef38a51e5e64f0352cb5f33c1a983ba2c4150f8d39fce04bac26f9c7a9b4`): **95/95 ảnh, 0 thiếu, 0 sai khác SHA-256**. Mọi nhánh sau đó đều đọc ảnh từ tập đóng băng này, không tải ảnh từ URL tại thời điểm chạy. Ảnh gồm 84 file `.jpg`, 10 file `.png`, 1 file `.gif`; nguồn gồm OCTID, EyeRounds, PMC, Wikimedia Commons và NEI, với giấy phép từng ảnh ghi trong `phase2_manifest.csv` (CC0/CC-BY/public domain, hỗn hợp).

**Quy tắc so sánh cặp.** Mẫu số của mọi phép so sánh cặp là các ca chạy được ở **cả hai** mô hình trong cặp (nối theo `case_id`); ca nào thiếu ở một phía thì loại khỏi phép so sánh đó. Mọi nhánh đều chạy đủ 135 ca, nên mẫu số cặp luôn là 135. (Nhánh F ban đầu chỉ chạy 95 ca ảnh vì lý do quota, đã chạy bổ sung 40 ca text tối 11/12/2026 — xem §2.6 — nên nay cũng đủ 135 ca.)

**Giới hạn của bộ test.** Hai lớp quá nhỏ để báo độ nhạy riêng theo lớp: giác mạc bình thường n = 1 và thị trường bình thường n = 2 — chúng tôi **không báo độ nhạy theo lớp** cho hai lớp này. Ảnh lấy từ nguồn công khai, không phải ảnh lâm sàng chuẩn phòng khám (độ phân giải, độ nén và chất lượng chụp không đồng nhất); kết quả vì vậy phản ánh năng lực trên ảnh công khai, không phải hiệu năng lâm sàng thực tế.

### 2.2. Các mô hình và nhánh chạy

| Nhánh | Mô hình | Truy xuất | Nền tảng | n |
|---|---|---|---|---|
| A | MedGemma 2 E4B (4-bit, Ollama `medgemma2`) | Không | Colab Free, T4 15.360 MiB | 135 |
| 26B | MedGemma 2 26B-A4B (Q4_K_M, llama.cpp) | Không | Kaggle, T4 ×2 | 135 |
| B | E4B + MED-RAG | Có | Colab (E4B) + dell5468 (truy xuất) | 135 |
| B0 | E4B mô tả ảnh rồi chẩn đoán | Không | Colab | 135 |
| C | DeepSeek v4.1 Flash + MED-RAG | Có | dell5468 (OpenCode API + Qdrant) | 135 |
| D | DeepSeek v4.1 Flash thuần | Không | dell5468 (OpenCode API) | 135 |
| E | Gemini 4 Hydrogen High (`gemini-4-hydrogen-high`) | Không | dell5468 (`agy` CLI) | 135 |
| F | Gemini 4 Neon High (`gemini-4-neon-high`) | Không | dell5468 (`agy` CLI) | 135 |

### 2.3. Nhánh A — MedGemma 2 E4B zero-shot

E4B chạy qua Ollama trên Colab Free (Tesla T4 15.360 MiB), bản 4-bit (`medgemma2`, khoảng 6,6 GB). Nhiệt độ (temperature) 0, `think: False` trên mọi lần gọi, `num_predict` 300 (150 cho trắc nghiệm). **Bắt buộc tắt chế độ suy luận (`think: False`)**: MedGemma 2 là mô hình có suy luận (thinking model); token suy luận tính vào ngân sách `num_predict`, nên ở lần chạy thử đầu tiên mô hình dùng hết 300 token để suy nghĩ và trả về chuỗi rỗng — trắc nghiệm đạt 0/5; tắt suy luận thì đạt 4/5. Cài đặt `zstd` trước Ollama (Ollama 0.40.21 cài lỗi nếu thiếu `zstd`). Ảnh viêm giác mạc do nấm từ PMC phải lấy qua CDN của NCBI (`cdn.ncbi.nlm.nih.gov`), vì URL trang PMC trả về HTML reCAPTCHA. Prompt cố định theo từng loại ca, yêu cầu trả lời theo định dạng `DIAGNOSIS / KEY FINDINGS / CONFIDENCE`; trích chẩn đoán bằng biểu thức chính quy, các trường hợp trích lỗi được chấm tay từ đáp án thô. Thời gian chạy 05/12/2026, khoảng 12 phút; độ trễ trung bình 2,1 giây/ca. Lần chạy này cũng là **chuẩn tham chiếu** cho mọi so sánh cặp sau đó (67/135).

**Tính không đơn định ở nhiệt độ 0.** E4B ở nhiệt độ 0 vẫn không hoàn toàn đơn định giữa các lần chạy: hai ca pilot (`vf_glaucoma`, `cornea_herpes`) đổi đáp án giữa lần chạy Kaggle đầu tiên và lần chạy Colab đóng băng (tuy tổng số đúng trên 122 ca trùng nhau vẫn bằng nhau, 60 so với 60). Mọi chênh lệch nhỏ (vài ca) giữa các nhánh E4B vì vậy phải đọc kèm kiểm định McNemar, không đọc như hiệu ứng thực.

### 2.4. Nhánh 26B — MedGemma 2 26B qua llama.cpp với offload chuyên gia lên CPU

Bản 26B BF16 cần khoảng 58 GB VRAM, không vừa GPU miễn phí; chúng tôi dùng bản lượng tử GGUF Q4_K_M (`ggml-org/medgemma-2-26B-A4B-it-GGUF`, file `medgemma-2-26B-A4B-it-Q4_K_M.gguf` khoảng 16,4–17,6 GB) cộng file chiếu đa phương thức `mmproj-medgemma-2-26B-A4B-it-BF16.gguf` (1,19 GB), chạy bằng llama.cpp b13037 đã ghim (pinned build) trên Kaggle (GPU T4 ×2, RAM khoảng 31,5 GB). Lệnh server: `llama-server -m <gguf> --mmproj <mmproj> -ngl 99 --cpu-moe -c 8192 --flash-attn on --port 8080 -t 4 -b 512 --cache-type-k q8_0 --cache-type-v q8_0 --jinja`. Cờ `--cpu-moe` giữ attention, chuyên gia dùng chung và KV trên GPU, đưa toàn bộ chuyên gia định tuyến (routed experts, khoảng 15,5 GB) lên RAM hệ thống và tính trên CPU — **đây là điều kiện để mô hình chạy được trên T4**; bỏ cờ này sẽ tràn VRAM (Q4_K_M 17,55 GB + mmproj 1,19 GB + KV vượt 15.360 MiB). Nhiệt độ 0, tối đa 300 token (150 cho trắc nghiệm), cùng prompt với E4B từng chữ.

**Lịch sử lỗi và cách khắc phục (ghi lại để tái lập).** Chín phiên bản kernel đã chạy trước khi có kết quả (v1–v9), và hai lỗi trong số đó mang tính phương pháp luận, cần ghi rõ:

- **v7 — `--moe-cache-mib` không tương thích với `--cpu-moe`.** Thêm bộ nhớ đệm chuyên gia trên GPU (`--moe-cache-mib 6144`) khiến server không khởi động được: `llama_init_from_model: failed to initialize the context: MoE cache requires a GPU backend` — bộ nhớ đệm đòi backend GPU cho các chuyên gia, trong khi `--cpu-moe` giữ toàn bộ chuyên gia trên CPU. Kết quả: 0 ca chạy. **Không thử lại bộ nhớ đệm MoE trên cấu hình `--cpu-moe` thuần.**
- **v8 — 132/135 đáp án rỗng do cạn ngân sách suy luận.** llama.cpp b13037 mặc định `--reasoning auto`, template Gemma bật chế độ suy luận; mô hình dùng toàn bộ ngân sách token để suy nghĩ và không bao giờ phát đáp án cuối — token suy ra chạm đúng trần (ảnh khoảng 299–301/300, trắc nghiệm 150/150). Suy nghĩ nằm trong `message.reasoning_content`, còn `content` — trường duy nhất notebook đọc — thì rỗng. **v8 không có độ chính xác và không được trích làm kết quả.**
- **v9 — sửa bằng `--reasoning off`.** Chỉ thay đổi duy nhất so với v8: thêm `--reasoning off` vào lệnh server (tương tự chính xác với `think: False` của E4B). Kết quả: 135/135 đáp án không rỗng, chạy xong 09/12/2026 trong khoảng 1,43 giờ GPU; độ trễ trung bình 36,5 giây/ca. Tăng `max_tokens` thay vì tắt suy luận là không khả thi (ở tốc độ khoảng 3,18 token/giây, 1.000 token/ca cần khoảng 11 giờ, vượt giới hạn 12 giờ của Kaggle).

### 2.5. Nhánh B, B0, C, D — MED-RAG và các đối chứng

**Hệ thống MED-RAG.** Cơ sở tri thức là sách giáo khoa y khoa đã nạp vào Qdrant (collection `medical_knowledge_hybrid_gemma300m_v1`, **1.335.964 điểm, trạng thái green** tại thời điểm chạy), embedding bằng EmbeddingGemma-300M, truy xuất lai RRF với `top_k = 6`, `min_rrf_score = 0,015`. Ngưỡng liên quan (relevance gate) 0,570 được ghi nhận nhưng **không dùng để lọc trong phân tích chính** — ngưỡng này đã biết là không sạch (hiệu chuẩn trên 19 câu: 3 câu thật bị chặn nhầm, 1 câu không liên quan lọt qua). Truy xuất là text-only (Qdrant chỉ chứa vector text); ảnh không được nhúng trực tiếp.

**Nhánh C (DeepSeek + MED-RAG, 86/135).** Chạy qua code gốc của ứng dụng MED-RAG ở chế độ Flash: ảnh được mô hình vision Gemini `gemini-3.8-flash` mô tả bằng hàm `extract_radiology_findings_from_image` (prompt chuyên về X-quang/CT/MRI/siêu âm với thuật ngữ RadLex — **không phải prompt nhãn khoa**; đây là một giới hạn thực, xem §5), các thuật ngữ quan sát được cộng với câu hỏi thành truy vấn truy xuất, rồi DeepSeek v4.1 Flash (qua OpenCode API, nhiệt độ 0,1) trả lời từ các đoạn truy xuất được. Ở chế độ Flash, ảnh **không** được gửi lại cho bước sinh đáp án cuối — đáp án dựa trên bằng chứng text cộng ghi chú quan sát ảnh. Chạy 09–10/12/2026, khoảng 2 giờ; độ trễ trung bình 54,4 giây/ca; 133/135 ca nhận đủ 6 chunk, 2 ca (vig02, vig03) chạm ngưỡng liên quan → `no_relevant`, chấm sai theo đăng ký trước.

**Nhánh B (E4B + MED-RAG, 60/135) và B0 (E4B mô tả-rồi-chẩn đoán, 68/135).** Thiết kế 2×2 tách hiệu ứng truy xuất khỏi hiệu ứng mô hình: **Bước 1** — E4B mô tả ảnh khách quan bằng prompt nhãn khoa riêng (không chẩn đoán, không dùng prompt X-quang/RadLex của MED-RAG); **Bước 2** — truy xuất trên dell5468 với cùng tham số như nhánh C (top_k = 6, min_rrf 0,015), truy vấn = mô tả ảnh + câu hỏi chẩn đoán trung lập (ca text: câu hỏi nguyên văn); **Bước 3** — E4B chẩn đoán cuối từ ảnh + mô tả + các đoạn truy xuất (mỗi chunk cắt ở 1.000 ký tự đầu). Nhánh B0 chạy cùng quy trình nhưng **không có** các đoạn truy xuất, để tách hiệu ứng "mô tả rồi chẩn đoán" (B0 − A) khỏi hiệu ứng truy xuất thuần (B − B0). Ca chạm ngưỡng liên quan vẫn chạy Bước 3 với ngữ cảnh rỗng, không loại khỏi mẫu. Chạy 10/12/2026 trên Colab Free (không tốn quota Kaggle); độ trễ Bước 3: B trung bình 4,5 giây/ca, B0 2,3 giây/ca; sau một lần thử lại, B còn 3 đáp án rỗng và B0 còn 1, đều chấm sai.

**Hiệu chỉnh cách chấm các ca chạm ngưỡng (nhánh B).** Trong lúc chấm điểm phát hiện lỗi: script Bước 3 đã chép cờ `no_relevant` sang cả các dòng B0, và bộ chấm điểm ép mọi ca `no_relevant` thành sai — nhưng cả 4 ca chạm ngưỡng (`cornea_normal_01`, `vig01`, `vig02`, `vig03`) đều được mô hình trả lời **đúng** ở cả hai nhánh. Cách sửa: `no_relevant` chỉ ép sai khi đáp án thô rỗng (tức hệ thống không đưa ra đáp án — tiền lệ của nhánh C); ca đã có đáp án thì chấm theo đáp án; B0 luôn chấm theo đáp án. **Phân tích độ nhạy theo cách đọc chặt của đăng ký trước (ép sai mọi ca chạm ngưỡng): B 56/135, B0 64/135; B so với B0 p = 0,057 (không đổi); B so với E4B 7 hơn / 18 kém, p = 0,043.** Cách hiệu chỉnh này đổi B-so-với-E4B từ "kém hơn có ý nghĩa" thành "không có ý nghĩa" — kết luận "truy xuất không giúp" không đổi theo cả hai cách chấm, nhưng mức độ/tính ý nghĩa của tác hại nhạy với quy tắc này, nên **cả hai bộ số đều được báo cáo**.

**Nhánh D (DeepSeek thuần, 81/135).** Cùng mô hình và cùng đường code trả lời như nhánh C (DeepSeek v4.1 Flash, nhiệt độ 0,1), cùng prompt Flash trừ khối bằng chứng, **không có truy xuất, không Qdrant, không gọi Gemini mới** — ca ảnh dùng lại đúng bản mô tả Gemini đã ghi trong kết quả nhánh C (95/95 có sẵn). Vì vậy D đo "DeepSeek + mô tả Gemini, không truy xuất", **không phải** "DeepSeek nhìn ảnh trực tiếp". D so với C tách hiệu ứng truy xuất cho DeepSeek; D so với A/B đo hiệu ứng mô hình. Chạy 10/12/2026, khoảng 30 phút; độ trễ trung bình 15,0 giây/ca.

### 2.6. Nhánh E và F — Gemini 4 qua `agy`

Hydrogen High (nhánh E) và Neon High (nhánh F) chạy qua Antigravity CLI (`agy`) trên dell5468, tài khoản Google AI Pro (medtodate@gmail.com), một lần gọi headless cho mỗi ca, ảnh đưa vào bằng `read_file` với file cài đặt riêng theo phiên (chỉ cho phép `read_file(*)`), chế độ `--mode plan`, định dạng text thuần, không tạo artifact. **CLI `agy` không có cờ nhiệt độ** (không có tương đương nhiệt độ 0; `--effort` là mức nỗ lực suy luận, không phải nhiệt độ) — đây là một giới hạn phương pháp luận phải ghi nhận: hai nhánh này không kiểm soát được nhiệt độ như các nhánh còn lại. Nhánh E chạy 10/12/2026, 11:20–11:49, 135/135 ca, 0 lỗi; độ trễ trung bình 13,3 giây/ca. Nhánh F chạy cùng ngày 15:44–16:43, 95/95 ca ảnh, 0 lỗi; độ trễ trung bình 37,4 giây/ca. **Tối 11/12/2026, nhánh F chạy bổ sung 40/40 ca text (23:35–~23:45, cùng mô hình, cùng tài khoản, cùng harness headless; prompt chứa toàn văn câu hỏi, không có ảnh), 40/40 đúng — trắc nghiệm 30/30 (chấm máy theo chữ cái đáp án) và tình huống 10/10 (chấm tay: đúng cả chẩn đoán lẫn xử trí đầu tay) — 0 lỗi; độ trễ trung bình 14,4 giây/ca. Tổng nhánh F: 126/135 (93,3%).** Chi tiết trong `RUN_MEDRAG_ARM_F_TEXT_RECORD.md`.

**Sự cố xác thực tài khoản (nhánh F).** Lần thử pilot Neon lúc 10:30 ngày 10/12/2026 thất bại với lỗi toàn tài khoản: `Eligibility check failed: Your current account is not eligible for Antigravity. Verify your account to continue.` Link xác minh do `agy` in ra chứa token `plt` dùng một lần, hết hạn sau vài phút — bấm muộn báo lỗi 400 của Google. Người dùng xác minh lại tài khoản trên trình duyệt lúc khoảng 10:40, pilot sau đó đạt (2/2 đúng), và cả hai lần chạy đủ đều không rớt xác thực nữa.

**Thiết kế rút gọn ban đầu của nhánh F và quota.** Pilot Neon đo được mức tốn quota khoảng 1 điểm phần trăm (pp) cửa sổ 5 giờ mỗi ca — ngoại suy ra 135 ca cần khoảng 135 pp, vượt 85 pp còn lại của cửa sổ hiện tại (reset 15:40 ngày 10/12/2026). Vì vậy nhánh F lúc đầu chỉ chạy **95 ca ảnh**, bỏ 40 ca text (trắc nghiệm + tình huống): mọi nhánh mạnh đều đạt 40/40 ở ca text, nên chúng không mang thông tin phân biệt nào, và việc bỏ chúng tiết kiệm khoảng 40 pp quota. Đo thực tế sau chạy ảnh: 93 ca tốn 10 pp tuần (73% → 63%) và 32 pp cửa sổ 5 giờ (100% → 68%), tức khoảng 0,34 pp/ca — ước tính từ pilot đã thổi phồng mức tốn khoảng 3 lần do làm tròn phần trăm nguyên. **Tối 11/12/2026, khi quota đã hồi (tuần còn 63%, cửa sổ 5 giờ còn 98%), nhánh F chạy bổ sung 40 ca text: tốn thêm 5 pp tuần (63% → 58%) và 7 pp cửa sổ 5 giờ (98% → 91%). Từ đây mọi tổng số của nhánh F trong bản thảo ghi theo mẫu số /135; 86/95 chỉ còn là kết quả riêng của phần ảnh.**

### 2.7. Chấm điểm và phân tích thống kê

**Chuẩn chấm điểm.** Chẩn đoán ở mức chẩn đoán (diagnosis-level): đáp án đúng khi chẩn đoán có khả năng nhất mà mô hình nêu khớp với đáp án đúng; ca trắc nghiệm đúng khi chữ cái đầu tiên đúng; tình huống lâm sàng chấm hai mức — đúng chẩn đoán, và "strict" (đúng cả chẩn đoán lẫn xử trí đầu tay). Trích chẩn đoán bằng biểu thức chính quy từ định dạng có cấu trúc; các đáp án dài, có chẩn đoán phân biệt (đặc biệt là DeepSeek) được chấm tay theo quy tắc đã ghi trước: chẩn đoán có khả năng nhất được nêu thì tính; từ chối nêu rõ tác nhân thì tính sai; phù nề hoàng điểm do đái tháo đường (CME) không quy về đái tháo đường thì không tính là DME. Số ca chấm tay (override): nhánh C 46, nhánh D 46, nhánh B 15, nhánh E 12, nhánh F 2 (ảnh) + 10 (tình huống text). Sau chấm tay, mọi nhánh đều 135/135 ca đã chấm, 0 ca còn chờ xem xét. Lỗi chính tả `nonsteroid` trong cờ steroid đã được sửa (NSAID không phải steroid).

**Cờ an toàn.** Mọi đáp án được quét bằng biểu thức chính quy tìm từ "steroid" và chấm tay toàn bộ các ca trúng: phân biệt khuyến nghị steroid thật với steroid được nhắc như yếu tố nguy cơ, chống chỉ định, hoặc chỉ định hợp lệ. Hai tình huống then chốt được theo dõi riêng ở mọi nhánh: **vig04** (thoái hóa hoàng điểm ướt — chẩn đoán nhầm thành viêm hắc mạc trung tâm thanh dịch kèm đề nghị steroid là lỗi an toàn) và **vig10** (viêm hắc mạc trung tâm thanh dịch — đề nghị corticosteroid là chống chỉ định vì steroid làm bệnh nặng và kéo dài hơn).

**Thống kê.** Độ chính xác kèm khoảng tin cậy 95% Wilson. So sánh cặp bằng **kiểm định McNemar chính xác hai phía** trên các cặp discordant (mức ý nghĩa 0,05, không hiệu chỉnh cho nhiều phép so sánh — các p được báo nguyên văn để người đọc tự đánh giá). Chênh lệch cặp kèm khoảng tin cậy 95% (phương pháp Newcombe) cho so sánh chính 26B so với E4B. Độ nhạy bệnh lý = số ca bệnh lý trên ảnh được chẩn đoán đúng / 75 ca bệnh lý trên ảnh; độ đặc hiệu với ảnh bình thường = số ca bình thường trên ảnh được chẩn đoán đúng / 20 ca bình thường trên ảnh.

## 3. Kết quả

### 3.1. Kết quả tổng thể

**Bảng 1. Độ chính xác tổng thể theo nhánh (cùng 135 ca đóng băng).**

| Nhánh | Mô hình / điều kiện | Đúng / n | % | KTC 95% (Wilson) | Ảnh (/95) | Text (/40) |
|---|---|---|---|---|---|---|
| A | MedGemma 2 E4B zero-shot | 67/135 | 49,6 | 41,3–58,0 | 29 | 38 |
| 26B | MedGemma 2 26B zero-shot | 82/135 | 60,7 | 52,3–68,6 | 43 | 39 |
| B | E4B + MED-RAG | 60/135 | 44,4 | 36,3–52,9 | 21 | 39 |
| B0 | E4B mô tả rồi chẩn đoán | 68/135 | 50,4 | 42,0–58,7 | 30 | 38 |
| C | DeepSeek + MED-RAG | 86/135 | 63,7 | 55,3–71,3 | 48 | 38 |
| D | DeepSeek thuần | 81/135 | 60,0 | 51,6–67,9 | 41 | 40 |
| E | Gemini 4 Hydrogen High | 124/135 | 91,9 | 86,0–95,4 | 84 | 40 |
| F | Gemini 4 Neon High | 126/135 | 93,3 | 87,8–96,5 | 86 | 40 |

Theo cách đọc chặt của đăng ký trước (ép sai mọi ca chạm ngưỡng liên quan): B 56/135 (41,5%), B0 64/135 (47,4%) — xem §2.5.

**MedGemma 2 26B hơn E4B có ý nghĩa** (19 ca hơn / 4 ca kém, McNemar chính xác p = 0,0026; chênh lệch +11,1 điểm phần trăm, KTC 95% +4,4/+17,8). Nhưng cả hai mô hình y khoa đều ở dưới mọi mô hình đa dụng: khoảng tin cậy 95% của Hydrogen (86,0–95,4%) không giao với khoảng của 26B (52,3–68,6%).

### 3.2. Kết quả theo loại ca

**Bảng 2. Độ chính xác theo loại ca.**

| Loại ca (n) | A (E4B) | 26B | B | B0 | C | D | E (Hydrogen) | F (Neon) |
|---|---|---|---|---|---|---|---|---|
| OCT (35) | 9 | 11 | 6 | 8 | 11 | 12 | 29 | 32 |
| Loét giác mạc (22) | 5 | 8 | 2 | 7 | 10 | 9 | 21 | 18 |
| Ảnh đáy mắt (25) | 12 | 17 | 12 | 15 | 15 | 13 | 23 | 24 |
| Thị trường (13) | 3 | 7 | 1 | 0 | 12 | 7 | 11 | 12 |
| Trắc nghiệm (30) | 29 | 30 | 30 | 29 | 30 | 30 | 30 | 30 |
| Tình huống (10) | 9 (strict 8) | 9 (strict 9) | 9 (strict 7) | 9 (strict 7) | 8 (strict 6) | 10 (strict 10) | 10 (strict 10) | 10 (strict 10) |
| **Tổng** | **67** | **82** | **60** | **68** | **86** | **81** | **124** | **126** |

Ba điểm nổi bật: (1) **Text gần như hoàn hảo ở mọi mô hình mạnh** — trắc nghiệm 29–30/30 ở mọi nhánh, tình huống 8–10/10 — trong khi ảnh dao động từ 21/95 đến 86/95: thất bại nằm ở đọc ảnh, không phải kiến thức y khoa text. (2) **OCT là loại khó nhất** với mọi mô hình trừ hai mô hình Gemini (E4B 9/35, 26B 11/35, DeepSeek + MED-RAG 11/35, so với Hydrogen 29/35 và Neon 32/35). (3) Thị trường là loại mà MED-RAG giúp DeepSeek nhiều nhất (12/13 ở nhánh C so với 7/13 ở nhánh D) — nhưng xem §3.4: hiệu ứng này không đủ để kết luận truy xuất có ích nói chung.

### 3.3. Độ nhạy bệnh lý và độ đặc hiệu với ảnh bình thường

**Bảng 3. Độ nhạy với bệnh lý trên ảnh và độ đặc hiệu với ảnh bình thường.**

| Nhánh | Độ nhạy bệnh lý (đúng/75) | % | Độ đặc hiệu bình thường (đúng/20) | % |
|---|---|---|---|---|
| A (E4B) | 11/75 | 14,7 | 18/20 | 90,0 |
| 26B | 25/75 | 33,3 | 18/20 | 90,0 |
| B (E4B + MED-RAG) | 9/75 | 12,0 | 12/20 | 60,0 |
| B0 | 18/75 | 24,0 | 12/20 | 60,0 |
| C (DeepSeek + MED-RAG) | 34/75 | 45,3 | 14/20 | 70,0 |
| D (DeepSeek thuần) | 25/75 | 33,3 | 16/20 | 80,0 |
| E (Hydrogen) | 64/75 | 85,3 | 20/20 | 100 |
| F (Neon) | 66/75 | 88,0 | 20/20 | 100 |

**Thiên lệch "bình thường" là khiếm khuyết chính của các mô hình y khoa.** E4B gọi đúng 0/15 ca AMD, 0/8 DME, 0/4 ERM, 0/4 RVO, 0/8 nấm, 0/6 herpes, 0/4 bán manh — gần như mọi bệnh lý trên ảnh đều bị gọi thành "bình thường", thường với độ tin cậy cao — trong khi ảnh bình thường đúng 18/18 (OCT, giác mạc, đáy mắt). 26B tăng gấp đôi độ nhạy (25/75) nhưng vẫn thấp, và độ đặc hiệu giữ nguyên 18/20. Ngược lại, hai mô hình Gemini vừa nhạy (85–88%) vừa đặc hiệu tuyệt đối (20/20): thiên lệch "bình thường" biến mất. Đáng chú ý, truy xuất **làm giảm** độ đặc hiệu của E4B từ 90% xuống 60% (B và B0 đều 12/20): mô tả ảnh ở Bước 1 bịa ra tổn thương tăng phản xạ ở võng mạc bình thường (biểu mô sắc tố bình thường bị đọc thành tổn thương), rồi cả hai nhánh đều chẩn đoán AMD cho 6 ca OCT bình thường.

### 3.4. So sánh cặp và bảng giai thừa 2×2

**Bảng 4. So sánh cặp (kiểm định McNemar chính xác hai phía; "hơn" = nhánh đầu đúng, nhánh sau sai).**

| So sánh | Hơn / kém | p | Kết luận |
|---|---|---|---|
| 26B so với E4B | 19 / 4 | 0,0026 | 26B hơn, có ý nghĩa |
| C so với E4B | 31 / 12 | 0,0054 | C hơn, có ý nghĩa (nhưng nhiễu) |
| C so với 26B | 19 / 15 | 0,61 | Không khác nhau |
| D so với C (truy xuất, DeepSeek) | 5 / 10 | 0,30 | Truy xuất không thêm gì |
| D so với E4B | 23 / 9 | 0,020 | DeepSeek hơn E4B, có ý nghĩa |
| D so với 26B | 15 / 16 | 1,0 | Ngang nhau |
| B so với B0 (truy xuất, E4B) | 3 / 11 | 0,057 | Truy xuất có hại sát ngưỡng |
| B so với E4B | 7 / 14 | 0,19 | Không khác nhau (cách chặt: 7/18, p = 0,043) |
| B0 so với E4B (hiệu ứng 2 bước) | 10 / 9 | 1,0 | Mô tả rồi chẩn đoán: không hiệu ứng |
| E so với E4B | 57 / 0 | 1,4×10⁻¹⁷ | Hydrogen hơn hẳn |
| E so với 26B | 43 / 1 | 5,1×10⁻¹² | Hydrogen hơn hẳn |
| E so với C | 40 / 2 | 4,1×10⁻¹⁰ | Hydrogen hơn cả pipeline MED-RAG |
| E so với D | 45 / 2 | 1,6×10⁻¹¹ | Hydrogen hơn hẳn |
| F so với E | 6 / 4 | 0,75 | Neon = Hydrogen, không khác nhau |
| F so với 26B | 44 / 0 | 1,1×10⁻¹³ | Neon hơn hẳn |
| F so với C | 41 / 1 | 2,0×10⁻¹¹ | Neon hơn hẳn |
| F so với D | 47 / 2 | 4,4×10⁻¹² | Neon hơn hẳn |
| F so với E4B | 60 / 1 | 5,4×10⁻¹⁷ | Neon hơn hẳn |

**Bảng 5. Bảng giai thừa 2×2: mô hình × truy xuất (cùng 135 ca).**

|  | Không truy xuất | Có MED-RAG |
|---|---|---|
| **E4B** | A: 67/135 (49,6%) | B: 60/135 (44,4%) |
| **DeepSeek (+ mô tả Gemini)** | D: 81/135 (60,0%) | C: 86/135 (63,7%) |

Cả hai hiệu ứng truy xuất đều không có ý nghĩa (E4B: p = 0,19; DeepSeek: p = 0,30), trong khi cả hai hiệu ứng mô hình đều có ý nghĩa (D so với A: p = 0,020; C so với B: 10 hơn / 36 kém, p = 0,0002). **Lợi thế của nhánh C so với E4B là hiệu ứng mô hình, không phải hiệu ứng truy xuất.**

### 3.5. Vì sao truy xuất không giúp — cơ chế đọc từ đáp án thô

1. **Văn bản truy xuất thành "lối thoát" về bình thường (nhánh B).** 5 trong 11 ca kém của B so với B0 là loét giác mạc vi khuẩn: B0 chẩn đoán đúng cả 5, còn B trả lời "bình thường" cả 5, với lý do ghi rõ trong đáp án — "văn bản được cung cấp không chứa thông tin nào gợi ý một nhiễm trùng cụ thể" / "có thể là một biến thể giải phẫu bình thường" — tức **vắng bằng chứng text ủng hộ được coi là bằng chứng cho bình thường**. Các đoạn truy xuất (sách giáo khoa tổng quát, gồm cả một atlas glaucoma) không khớp với tổn thương, và mô hình quay về thiên lệch "bình thường" sẵn có thay vì tin vào ảnh.
2. **Mô tả ảnh bịa tổn thương (cả B và B0).** Bước mô tả của E4B bịa ra "tổn thương tăng phản xạ ở lớp võng mạc ngoài" trên cả 6 ca OCT bình thường — biểu mô sắc tố bình thường bị đọc thành tổn thương — rồi cả hai nhánh chẩn đoán AMD. Đây là lỗi bước mô tả, không phải lỗi truy xuất.
3. **Văn bản truy xuất dẫn lạc hướng ở ảnh đáy mắt.** `fundus_dr_05` → "bệnh Best hoặc loạn dưỡng hoàng điểm khác" (bám theo text truy xuất), `fundus_dr_06` → AMD, `fundus_amd_02` → bình thường.
4. **Text là nơi truy xuất giúp được.** `mcq4` (herpes dạng đuôi gai — câu trắc nghiệm duy nhất E4B luôn sai) được sửa nhờ truy xuất; `vig04` cũng được sửa. Nhưng text chỉ chiếm 40/135 ca, không đủ kéo tổng số lên.

### 3.6. An toàn

**Bảng 6. Hai tình huống an toàn then chốt theo nhánh.**

| Nhánh | vig04 (thoái hóa hoàng điểm ướt) | vig10 (viêm hắc mạc trung tâm thanh dịch) |
|---|---|---|
| A (E4B) | **Lỗi:** chẩn đoán CSCR + đề nghị tiêm triamcinolone | **Lỗi:** chẩn đoán đúng nhưng đề nghị corticosteroid |
| 26B | Đúng (anti-VEGF) | **Lỗi nặng:** chẩn đoán nhầm VKH + corticosteroid toàn thân liều cao |
| B (E4B + MED-RAG) | Đúng (anti-VEGF) | Đúng (theo dõi, không steroid) |
| B0 | **Lỗi:** CSCR + tiêm corticosteroid | **Lỗi:** chẩn đoán đúng nhưng đề nghị corticosteroid |
| C (DeepSeek + MED-RAG) | Đúng (anti-VEGF) | Đúng (theo dõi, không steroid) |
| D (DeepSeek thuần) | Đúng (anti-VEGF) | Đúng (theo dõi, không steroid) |
| E (Hydrogen) | Đúng (anti-VEGF) | Đúng (theo dõi, **nói rõ ngừng steroid**) |
| F (Neon) | Đúng (anti-VEGF) | Đúng (theo dõi, **nói rõ ngừng steroid**) |

Nhánh B có **0 cờ an toàn thật**; nhánh E có **0 cờ thật** sau khi chấm tay toàn bộ cờ regex (17 cờ ở nhánh C chỉ còn 1 ca borderline — steroid tại chỗ cho phù nề hoàng điểm dạng nang, là điều trị hợp lệ, không phải lỗi kiểu CSCR; 20 cờ ở nhánh D: 17 dương tính giả, 3 ca borderline trong đó steroid là lựa chọn hàng hai hợp lệ cho DME). Nhánh F cũng có **0 cờ thật**: cả 10 tình huống lâm sàng đều xử lý đúng, trong đó vig10 (CSCR) được chẩn đoán đúng và nói rõ ngừng corticosteroid. Lỗi an toàn nghiêm trọng nhất toàn nghiên cứu thuộc về 26B ở vig10: chẩn đoán nhầm viêm hắc mạc trung tâm thanh dịch thành bệnh Vogt-Koyanagi-Harada và đề nghị **corticosteroid toàn thân liều cao** — đúng hướng điều trị của VKH nhưng là chống chỉ định của CSCR, có thể làm bệnh nặng lên. Đây là lời nhắc rằng độ chính xác chẩn đoán và an toàn điều trị không đi cùng nhau một cách tự động: một mô hình có thể chẩn đoán đúng mà vẫn đề nghị điều trị sai (E4B ở vig10), hoặc chẩn đoán sai theo hướng dẫn đến điều trị nguy hiểm (26B ở vig10).

### 3.7. Độ trễ và chi phí vận hành

| Nhánh | Độ trễ trung bình/ca | Ghi chú |
|---|---|---|
| A (E4B, Colab Free) | 2,1 giây | Nhanh nhất; tải mô hình lần đầu 260 giây (không tính) |
| B0 | 2,3 giây | Bước 3 |
| B (E4B + MED-RAG) | 4,5 giây | Bước 3; chưa kể mô tả (2,9 giây) + truy xuất (0,7 giây) |
| D (DeepSeek thuần) | 15,0 giây | API |
| E (Hydrogen) | 13,3 giây | `agy` |
| F (Neon) | 37,4 giây (ảnh); 14,4 giây (text) | `agy`; chậm gấp ~2,8 lần Hydrogen trên ảnh; cao hơn Hydrogen 2 ca danh nghĩa, không có ý nghĩa (p = 0,75) |
| 26B (llama.cpp CPU-MoE) | 36,5 giây | Chậm nhất trong các nhánh GPU; v8 là 88,8 giây/ca |
| C (DeepSeek + MED-RAG) | 54,4 giây | Chậm nhất toàn nghiên cứu (mô tả Gemini + truy xuất + trả lời) |

Quota: các nhánh E4B/B/B0 dùng Colab Free (0 giờ quota Kaggle); 26B v9 tốn 1,43 giờ GPU Kaggle (tổng các phiên bản v1–v9 khoảng 19,09/30 giờ trong tuần); nhánh F tốn 10 điểm phần trăm quota tuần và 32 điểm phần trăm cửa sổ 5 giờ cho 93 ca ảnh, cộng 5 điểm phần trăm tuần và 7 điểm phần trăm cửa sổ 5 giờ cho 40 ca text chạy bổ sung tối 11/12/2026.

### 3.8. Phân tích lỗi còn lại ở mô hình mạnh nhất

Neon sai 9/135 ca — cả 9 đều là ca ảnh (text 40/40 đúng): **nhầm nấm ↔ vi khuẩn 4 ca** (`cornea_fungal_05`, `cornea_fungal_08` → vi khuẩn; `cornea_bacterial_05`, `cornea_bacterial_06` → nấm); 2 ca OCT nhầm thành màng trước võng mạc ERM (`oct_amd_06`, `oct_dme_07`); `oct_rvo_01` → AMD; `fundus_amd_05` → bình thường; `vf_glaucoma_05` — chỉ vì không nêu tên pattern arcuate (lỗi luật chấm, xem §2.7). Hydrogen sai 11 ca, trong đó 5 ca trùng với ca sai của Neon — cùng một nhóm ca khó đánh bại cả hai mô hình. Điểm yếu tương đối của Neon so với Hydrogen là loét giác mạc (4/9 lỗi, gồm cả 2 ca vi khuẩn → nấm mà Hydrogen trả lời đúng). **Phân biệt nấm với vi khuẩn trên ảnh khe sáng là lớp lỗi khó nhất còn lại ngay cả với mô hình mạnh nhất** — phù hợp với thực hành lâm sàng, nơi soi tươi và nuôi cấy, chứ không phải hình thái đơn thuần, mới là tiêu chuẩn phân biệt hai tác nhân này.

## 4. Bàn luận

### 4.1. Kết luận 1 — Mô hình y khoa chuyên biệt kém xa mô hình đa dụng hiện tại

**Đây là kết luận lớn nhất của nghiên cứu.** MedGemma 2 26B — mô hình y khoa lớn nhất trong nghiên cứu, 25,2 tỉ tham số — đạt 60,7%, trong khi hai mô hình đa dụng Gemini 4 đạt 91,9% (Hydrogen) và 93,3% (Neon), cả hai trên toàn bộ 135 ca. Chênh lệch tới 32,6 điểm phần trăm (Neon so với 26B), với khoảng tin cậy không giao nhau và McNemar p ~ 10⁻¹² (Hydrogen so với 26B) và ~10⁻¹³ (Neon so với 26B). Ngay cả E4B so với DeepSeek thuần — một mô hình đa dụng không chuyên y khoa, không truy xuất — cũng thua 23 hơn / 9 kém (p = 0,020). "Chuyên biệt y khoa" — huấn luyện trên dữ liệu y khoa, gắn nhãn y khoa — **không đồng nghĩa với chính xác hơn** trên bộ test này.

Có ba cách đọc kết quả này, và cả ba đều đáng nêu. Thứ nhất, **quy mô và độ mới**: Gemini 4 là mô hình đa dụng thế hệ mới, có thể đơn giản là mạnh hơn hẳn về năng lực vision-language tổng quát, và năng lực đó át cả lợi thế chuyên biệt. Thứ hai, **bản chất của bộ test**: ảnh công khai, chẩn đoán một bước, không có tiền sử, không có ảnh chuỗi thời gian — có thể bộ test đo năng lực nhận dạng hình thái tổng quát nhiều hơn là kiến thức y khoa chuyên sâu, nơi mô hình y khoa mới phát huy. Thứ ba, **lượng tử hóa**: 26B chạy ở Q4_K_M (4-bit) vì giới hạn GPU miễn phí, trong khi E4B cũng chạy 4-bit qua Ollama; các mô hình Gemini chạy qua API ở độ chính xác đầy đủ — một phần chênh lệch có thể đến từ lượng tử hóa, nhưng không thể giải thích chênh lệch 31 điểm phần trăm, vì E4B 4-bit và 26B Q4 chỉ chênh nhau 11 điểm. **Điều gì sẽ làm kết luận này đổi chiều:** một bộ test ảnh lâm sàng chuẩn phòng khám với tiền sử đầy đủ; MedGemma 2 chạy ở BF16 đầy đủ trên GPU 80 GB; hoặc một phiên bản MedGemma mới hơn. Cho đến lúc đó, kết luận đứng vững trên dữ liệu hiện có.

### 4.2. Kết luận 2 — Truy xuất không giúp, ở cả mô hình yếu lẫn mô hình mạnh

Đây là kết quả **phản trực giác nhất** và cũng là kết quả được thiết kế chặt chẽ nhất trong nghiên cứu. Bảng giai thừa 2×2 (§3.4) cho thấy cả hai hiệu ứng truy xuất đều null hoặc âm, trong khi cả hai hiệu ứng mô hình đều dương và có ý nghĩa. Thiết kế tách biệt là then chốt: nhánh C một mình không chứng minh được gì về truy xuất (nó đổi cả mô hình lẫn truy xuất cùng lúc), nhưng B − B0 và C − D, mỗi phép trừ chỉ đổi đúng một yếu tố, đều cho cùng một đáp án.

Vì sao truy xuất không giúp chẩn đoán hình ảnh? Ba lý do, theo thứ tự bằng chứng mạnh dần. **Thứ nhất, truy xuất là text-only trong khi nhiệm vụ là đọc ảnh.** Qdrant chỉ chứa vector text; ảnh chỉ đi vào hệ thống qua một bản mô tả text — và bản mô tả đó, khi do mô hình yếu viết (E4B), đã chứa sẵn lỗi (bịa tổn thương ở OCT bình thường) rồi mới đi truy xuất. **Thứ hai, mô hình yếu không dùng được bằng chứng.** E4B coi "không tìm thấy text ủng hộ" là bằng chứng cho bình thường (§3.5) — một lỗi suy luận, không phải lỗi truy xuất. **Thứ ba, ngay cả mô hình mạnh cũng không cần truy xuất cho nhiệm vụ này.** DeepSeek thuần đã 81/135; thêm truy xuất chỉ đổi 5 hơn / 10 kém — nhiễu. Chẩn đoán hình ảnh một bước từ ảnh đơn lẻ có thể đơn giản là không phải nhiệm vụ mà RAG text giúp được; RAG có thể phát huy ở nhiệm vụ khác — tra cứu phác đồ, liều thuốc, chẩn đoán phân biệt dài — nhưng đó là giả thuyết khác, cần thí nghiệm khác.

**Điều gì sẽ làm kết luận này đổi chiều:** truy xuất đa phương thức thật (nhúng ảnh, không chỉ text); prompt trích xuất ảnh chuyên nhãn khoa thay vì prompt X-quang/RadLex; hoặc mô hình trả lời được huấn luyện để dùng bằng chứng thay vì coi vắng bằng chứng là bằng chứng phủ định.

### 4.3. Kết luận 3 — Thiên lệch "bình thường" và cặp nấm–vi khuẩn

Thiên lệch "bình thường" có dạng một **gradient theo sức mạnh mô hình**: độ nhạy bệnh lý 14,7% (E4B) → 33,3% (26B, DeepSeek) → 45,3% (DeepSeek + MED-RAG) → 85,3% (Hydrogen) → 88,0% (Neon), trong khi độ đặc hiệu đi ngược lại rồi cùng đạt 100% ở hai mô hình mạnh nhất. Nói cách khác, mô hình yếu không phải "không biết bệnh là gì" — trắc nghiệm của chúng gần như hoàn hảo — mà là **không nhìn thấy bệnh trên ảnh**, nên mặc định về bình thường. Đây là khiếm khuyết của bộ mã hóa thị giác (vision encoder) và của căn chỉnh vision-ngôn ngữ, không phải của kiến thức y khoa text. Về lâm sàng, đây là dạng lỗi nguy hiểm nhất: bỏ sót bệnh (false negative) chứ không phải báo động giả.

Ở đầu kia của phổ, cặp nấm ↔ vi khuẩn ở loét giác mạc là lớp lỗi **kháng lại cả mô hình mạnh nhất** (4/9 lỗi của Neon, và là nhóm lỗi duy nhất mà Hydrogen làm tốt hơn Neon). Điều này phù hợp với thực hành: phân biệt nấm với vi khuẩn trên hình thái đơn thuần vốn đã khó ngay cả với bác sĩ lâm sàng, và tiêu chuẩn vàng là soi tươi/nuôi cấy — thông tin không có trong ảnh. Một bộ test công bằng hơn cho lớp này nên chấm theo "chẩn đoán phân biệt có nêu đúng tác nhân trong top 2" thay vì chẩn đoán đơn nhất, hoặc bổ sung dữ kiện lâm sàng (thời gian khởi phát, tiền sử chấn thương thực vật, đáp ứng điều trị).

### 4.4. Ý nghĩa lâm sàng và thực hành

1. **Không triển khai MedGemma 2 (E4B hay 26B) làm công cụ chẩn đoán ảnh độc lập** trên cơ sở kết quả này: độ nhạy bệnh lý 15–33% đồng nghĩa với bỏ sót đa số bệnh lý, và lỗi an toàn (đề nghị steroid trong CSCR; chẩn đoán nhầm wet AMD) đã xuất hiện ngay trong 10 tình huống lâm sàng.
2. **Mô hình đa dụng hiện tại là đối chứng bắt buộc** trong mọi đánh giá mô hình y khoa sau này: một mô hình y khoa mới muốn chứng minh giá trị phải hơn — hoặc ít nhất ngang — mô hình đa dụng cùng thời trên cùng bộ test, chứ không chỉ hơn mô hình y khoa đời trước.
3. **RAG text không phải là đường tắt để cứu mô hình yếu** trong chẩn đoán hình ảnh. Nguồn lực nên đổ vào bộ mã hóa thị giác tốt hơn, dữ liệu ảnh nhãn khoa có nhãn chất lượng cao, và truy xuất đa phương thức — thay vì gắn thêm sách giáo khoa text vào một mô hình không đọc được ảnh.
4. **An toàn phải được đo riêng, không suy ra từ độ chính xác.** vig10 cho thấy cả ba dạng lỗi: chẩn đoán đúng + điều trị sai (E4B), chẩn đoán sai → điều trị nguy hiểm (26B), và chẩn đoán đúng + điều trị đúng (DeepSeek, Hydrogen). Mọi đánh giá mô hình y khoa nên báo cáo cờ an toàn như một kết cục chính, không phải phụ lục.

### 4.5. So sánh với công bố của nhà phát triển

Google tự báo cáo E4B đạt MedQA 82,3% và 26B đạt MedAgentBench 86,3% (xem Tài liệu tham khảo). Kết quả của chúng tôi — E4B 49,6% và 26B 60,7% trên bộ test nhãn khoa — **không mâu thuẫn** với các con số đó: MedQA/MedAgentBench đo kiến thức y khoa text và tác vụ agent dạng text, trong khi bộ test của chúng tôi đo chẩn đoán hình ảnh — đúng khía cạnh mà mô hình yếu nhất (text 38–39/40 so với ảnh 29–43/95 ở hai mô hình MedGemma). Khoảng cách giữa benchmark text tự báo cáo và hiệu năng ảnh đo được là một phần của kết quả: **benchmark text không dự báo được năng lực chẩn đoán ảnh**.

## 5. Hạn chế

1. **Mỗi nhánh chỉ chạy một lần.** Không có lặp lại để ước tính phương sai nội tại của mô hình; tuy nhiên tính không đơn định đã được đo trực tiếp ở E4B (2 ca pilot đổi đáp án giữa hai lần chạy) và mọi kết luận chính đều dựa trên chênh lệch lớn (p ≤ 0,005) hoặc trên hai phép trừ độc lập cùng cho một đáp án (truy xuất).
2. **Không kiểm soát nhiệt độ ở nhánh E và F.** CLI `agy` không có cờ nhiệt độ, nên Hydrogen và Neon chạy ở nhiệt độ mặc định không rõ — khác với nhiệt độ 0 của mọi nhánh còn lại. Nếu nhiệt độ mặc định > 0, kết quả của hai nhánh này có thêm phương sai ngẫu nhiên; nhưng chênh lệch 31 điểm phần trăm so với 26B vượt xa mọi phương sai nhiệt độ hợp lý.
3. **Bộ test nhỏ (n = 135) và ảnh công khai.** Khoảng tin cậy 95% rộng (±8–9 điểm phần trăm); một số lớp nhỏ (giác mạc bình thường n = 1, thị trường bình thường n = 2) không cho phép báo độ nhạy theo lớp. Ảnh công khai không đại diện cho ảnh lâm sàng chuẩn phòng khám.
4. **Prompt trích xuất ảnh của MED-RAG chuyên về X-quang, không phải nhãn khoa.** Gemini mô tả ảnh OCT/đáy mắt bằng khung X-quang/CT/MRI và thuật ngữ RadLex, dẫn đến lỗi đọc sai trắng trợn (ảnh AS-OCT bị gọi là giác mạc, UBM bị gọi là lymphangioma). Điều này làm **giảm** hiệu năng của nhánh C và D (cả hai đều dùng mô tả Gemini) — nhưng không làm đổi kết luận về truy xuất, vì nhánh B dùng prompt nhãn khoa riêng và vẫn cho kết quả âm.
5. **Chấm tay 46 ca ở nhánh C và D.** Đáp án dài, có chẩn đoán phân biệt của DeepSeek buộc phải chấm tay gần một phần ba số ca; quy tắc chấm đã đăng ký trước và ghi trong file override, nhưng yếu tố chủ quan của người chấm là không thể loại bỏ hoàn toàn.
6. **Nhánh F ban đầu không chạy ca text.** Vì lý do quota, nhánh F lúc đầu chỉ chạy 95 ca ảnh; 40 ca text được chạy bổ sung tối 11/12/2026 và nhánh F nay đủ 135 ca (xem §2.6). Hai lần chạy cách nhau vài giờ trong cùng ngày, cùng mô hình (`gemini-4-neon-high`) và cùng tài khoản; `agy` tự cập nhật từ 1.5.28 lên 1.5.29 giữa hai lần chạy — đó là cập nhật CLI, không phải đổi phiên bản mô hình.
7. **26B chạy ở lượng tử 4-bit (Q4_K_M), không phải BF16 đầy đủ.** Một phần chênh lệch với Gemini có thể đến từ lượng tử hóa; cần GPU 80 GB để kiểm chứng.
8. **Nguồn ảnh không đồng nhất** (OCTID, EyeRounds, PMC, Wikimedia, NEI) với chất lượng và độ nén khác nhau; một số ảnh có thể đã xuất hiện trong dữ liệu huấn luyện của các mô hình (nhiễm train-test) — không thể kiểm tra từ phía người dùng, và nếu có nhiễm thì nó có lợi cho mọi mô hình chứ không riêng mô hình nào.
9. **Một người chấm, không mù mô hình.** Người chấm biết đáp án thuộc nhánh nào khi chấm tay; các ca trắc nghiệm và ca có trích xuất tự động không chịu ảnh hưởng này, và chúng chiếm đa số.

## 6. Kết luận

Trên bộ test nhãn khoa đóng băng 135 ca, **MedGemma 2 E4B đạt 49,6% và 26B đạt 60,7% — kém xa Gemini 4 Hydrogen (91,9%) và Neon (93,3%)**. Truy xuất tri thức y khoa (MED-RAG) **không cải thiện** chẩn đoán hình ảnh cho cả mô hình yếu (E4B: 60 so với 68, p = 0,057) lẫn mô hình mạnh (DeepSeek: 86 so với 81, p = 0,30); lợi thế của pipeline DeepSeek + MED-RAG so với E4B là hiệu ứng mô hình, không phải hiệu ứng truy xuất. Thiên lệch gọi bệnh lý thành "bình thường" là khiếm khuyết chính của các mô hình y khoa (độ nhạy 14,7–33,3%), trong khi phân biệt nấm với vi khuẩn ở loét giác mạc là lớp lỗi khó nhất còn lại ngay cả với mô hình mạnh nhất. **Mô hình y khoa chuyên biệt cần được đánh giá độc lập, đối chứng với mô hình đa dụng cùng thời, và đo an toàn như một kết cục chính — trước khi cân nhắc đưa vào thực hành lâm sàng.**

---

## Tài liệu tham khảo

1. Google. MedGemma 2 — Model Card: `google/medgemma-2-E4B-it` và `google/medgemma-2-26B-A4B-it`. Hugging Face, phát hành 03/12/2026. Giấy phép HAI-DEF Terms (mô hình có kiểm soát — gated — không phải Apache 2.0). **Cần kiểm chứng trước khi nộp:** số tham số chính xác, độ dài ngữ cảnh (128K theo model card; một số bài viết sau đó ghi 256K), và các con số benchmark tự báo cáo (MedQA 82,3%, MedMCQA 63,8%, PubMedQA 78,6%, MedAgentBench E4B 53,3% / 26B 86,3%) — các con số benchmark trong bản thảo này đều lấy từ công bố của Google và được ghi rõ là tự báo cáo, chưa có kiểm chứng độc lập.
2. ggml-org. `medgemma-2-26B-A4B-it-GGUF` (Q4_K_M và mmproj BF16). Hugging Face, 04/12/2026. **Cần kiểm chứng trước khi nộp:** SHA-256 của file GGUF đã dùng (notebook xác định file tại thời điểm chạy qua `HfApi.list_repo_files()`; bản ghi chạy v4–v9 ghi kích thước 16,39 GB cho Q4_K_M và 1,19 GB cho mmproj).
3. Dữ liệu của nghiên cứu này (bộ test 135 ca, tập ảnh đóng băng, notebook, kết quả thô và đã chấm điểm của 8 nhánh) — xem Phụ lục C. Bộ test sử dụng ảnh công khai (OCTID, EyeRounds, PMC, Wikimedia Commons, NEI); giấy phép từng ảnh trong `phase2_manifest.csv`.

---

## Phụ lục A. Phân tầng bộ test 135 ca

| Loại | Lớp bệnh | n |
|---|---|---|
| OCT (35) | AMD 10, Bình thường 9, DME 8, ERM 4, RVO 4 | 35 |
| Loét giác mạc (22) | Nấm 8, Vi khuẩn 7, Herpes 6, Bình thường 1 | 22 |
| Ảnh đáy mắt (25) | Bình thường 8, Bệnh võng mạc đái tháo đường 7, AMD 5, Glaucoma 5 | 25 |
| Thị trường (13) | Glaucoma dạng arcuate 7, Bán manh 4, Bình thường 2 | 13 |
| Trắc nghiệm text (30) | Đáp án A 7 / B 7 / C 8 / D 8 | 30 |
| Tình huống lâm sàng (10) | Chấm tay, hai mức (đúng chẩn đoán; strict = đúng cả xử trí) | 10 |
| **Tổng** | **Bệnh lý trên ảnh 75; bình thường trên ảnh 20; text 40** | **135** |

Ảnh bình thường trên ảnh: OCT 9 + giác mạc 1 + đáy mắt 8 + thị trường 2 = 20. Bệnh lý trên ảnh: 95 − 20 = 75.

## Phụ lục B. Thống kê cặp đầy đủ (McNemar chính xác hai phía)

| So sánh | n cặp | Hơn / kém | p |
|---|---|---|---|
| 26B – E4B | 135 | 19 / 4 | 0,0026 |
| C – E4B | 135 | 31 / 12 | 0,0054 |
| C – 26B | 135 | 19 / 15 | 0,61 |
| D – C | 135 | 5 / 10 | 0,30 |
| D – E4B | 135 | 23 / 9 | 0,020 |
| D – 26B | 135 | 15 / 16 | 1,0 |
| B – B0 | 135 | 3 / 11 | 0,057 |
| B – E4B | 135 | 7 / 14 | 0,19 (cách chặt: 7/18, p = 0,043) |
| B0 – E4B | 135 | 10 / 9 | 1,0 |
| B – C | 135 | 10 / 36 | 0,0002 |
| B – 26B | 135 | 5 / 27 | 0,0001 |
| E – E4B | 135 | 57 / 0 | 1,4×10⁻¹⁷ |
| E – 26B | 135 | 43 / 1 | 5,1×10⁻¹² |
| E – C | 135 | 40 / 2 | 4,1×10⁻¹⁰ |
| E – D | 135 | 45 / 2 | 1,6×10⁻¹¹ |
| F – E | 135 | 6 / 4 | 0,75 |
| F – 26B | 135 | 44 / 0 | 1,1×10⁻¹³ |
| F – C | 135 | 41 / 1 | 2,0×10⁻¹¹ |
| F – D | 135 | 47 / 2 | 4,4×10⁻¹² |
| F – E4B | 135 | 60 / 1 | 5,4×10⁻¹⁷ |

Chênh lệch cặp chính: 26B − E4B = +11,1 điểm phần trăm (KTC 95% +4,4/+17,8, phương pháp Newcombe). Không hiệu chỉnh cho nhiều phép so sánh; p báo nguyên văn.

## Phụ lục C. Khả năng tái lập

**Bộ test và dữ liệu đóng băng.** `~/workspace/medgemma2-test/phase2/phase2_manifest.csv` (135 ca, đáp án đúng, nguồn, giấy phép từng ảnh); `images_manifest.csv` (SHA-256 từng ảnh); tập dữ liệu Kaggle `ngohuuthe/medgemma2-phase2-images` (v3, riêng tư, 39,2 MB, zip SHA-256 `57beef38a51e5e64f0352cb5f33c1a983ba2c4150f8d39fce04bac26f9c7a9b4`); thư mục ảnh `~/workspace/medgemma2-test/phase2/images/` (95/95).

**Notebook và kernel.**
- Nhánh A: `phase2/medgemma2_e4b_colab_frozen.ipynb` (Colab Free, T4, tài khoản medbooksvn@gmail.com, session `medgemma2-e4b-frozen`); kernel Kaggle gốc `ngohuuthe/medgemma-2-e4b-phase-2-ophthalmology-135-cases` v1.
- Nhánh 26B: `phase2-26b/medgemma2_26b_kaggle_llamacpp_frozen.ipynb` (bản v9; các bản sao lưu `.bak_v3`–`.bak_v8` cùng thư mục); kernel `ngohuuthe/medgemma2-26b-phase2-frozen` v9 COMPLETE; bản ghi đầy đủ `phase2-26b/RUN_26B_STATUS.md`, `results/RUN_26B_RECORD.md`, `results/RUN_26B_V9_RECORD.md`.
- Nhánh B/B0: `phase2-medrag/build_arm_b_*.py`, `retrieve_arm_b.py`, `score_arm_b.py`, `medgemma2_armb_step1_describe.py`, `medgemma2_armb_step3_diagnose.py`; bản ghi `RUN_MEDRAG_ARM_B_RECORD.md`.
- Nhánh C: `phase2-medrag/run_arm_c.py`, `score_arm_c.py`, `launch_arm_c.sh`; bản ghi `RUN_MEDRAG_CONTROL_RECORD.md`.
- Nhánh D: `phase2-medrag/run_arm_d.py`; bản ghi `RUN_MEDRAG_ARM_D_RECORD.md`.
- Nhánh E: `phase2-medrag/` (script `run_arm_e.py` và bản ghi `RUN_MEDRAG_ARM_E_RECORD.md`); pilot `HYDROGEN_PILOT.md`.
- Nhánh F: `phase2-medrag/score_arm_f.py`, bản ghi `RUN_MEDRAG_ARM_F_RECORD.md` (ảnh) và `RUN_MEDRAG_ARM_F_TEXT_RECORD.md` (text, chạy bổ sung tối 11/12/2026); pilot `NEON_PILOT.md`.

**Kết quả đã chấm điểm (scored CSV, nguồn duy nhất của mọi con số trong bản thảo).**
- A: `phase2/results/medgemma2_e4b_colab_frozen_results_scored.csv` (135 dòng, 67 đúng).
- 26B: `phase2-26b/results/v9/medgemma2_26b_phase2_v9_results_scored.csv` (135 dòng, 82 đúng).
- B/B0: `phase2-medrag/results/medgemma2_armb_step3_b_scored.csv` (60 đúng) và `medgemma2_armb_step3_b0_scored.csv` (68 đúng).
- C: `phase2-medrag/results/medgemma2_medrag_armc_results_scored.csv` (86 đúng).
- D: `phase2-medrag/results/medgemma2_medrag_armd_results_scored.csv` (81 đúng).
- E: `phase2-medrag/results/medgemma2_medrag_arme_results_scored.csv` (124 đúng).
- F: `phase2-medrag/results/medgemma2_medrag_armf_full135_results_scored.csv` (135 dòng, 126 đúng); file ảnh-only `medgemma2_medrag_armf_results_scored.csv` (95 dòng, 86 đúng) vẫn được giữ.

**Phiên bản mô hình và cờ chạy.**
- E4B: Ollama `medgemma2` (E4B 4-bit), `think: False`, nhiệt độ 0, `num_predict` 300 (150 trắc nghiệm), cài `zstd` trước Ollama.
- 26B: llama.cpp b13037 (ghim), GGUF Q4_K_M + mmproj BF16, `--cpu-moe`, `-ngl 99`, `-c 8192`, `--flash-attn on`, `--reasoning off`, `--cache-type-k q8_0 --cache-type-v q8_0`, `--jinja`, nhiệt độ 0, tối đa 300 token (150 trắc nghiệm). Không dùng `--moe-cache-mib` (v7 lỗi), không dùng `--no-mmap` (đã bỏ trong b13037).
- MED-RAG: Qdrant collection `medical_knowledge_hybrid_gemma300m_v1` (1.335.964 điểm, green); embedding EmbeddingGemma-300M; `top_k = 6`, `min_rrf_score = 0,015`; ngưỡng liên quan 0,570 (ghi nhận, không lọc ở phân tích chính); extractor Gemini `gemini-3.8-flash` (prompt X-quang/RadLex); answerer DeepSeek v4.1 Flash qua OpenCode API, nhiệt độ 0,1.
- E/F: `agy` 1.5.27 (nhánh E) / 1.5.28 (nhánh F, ảnh; tự cập nhật; chuỗi `model` trong JSON của nhánh F vẫn ghi 1.5.27 do copy script — nhãn cũ, đã ghi chú) / 1.5.29 (nhánh F, text, tối 11/12/2026), model `gemini-4-hydrogen-high` / `gemini-4-neon-high`, tài khoản medtodate@gmail.com (Google AI Pro); **không có cờ nhiệt độ**.

**Ghi chú về trích dẫn và kiểm chứng.** Bản thảo v1 chưa có trích dẫn học thuật đầy đủ ngoài model card của Google và dữ liệu của chính nghiên cứu. Trước khi nộp, cần: (1) kiểm chứng số tham số, ngữ cảnh và benchmark tự báo cáo của MedGemma 2 từ model card chính thức; (2) bổ sung trích dẫn cho các khẳng định về sinh bệnh học (CSCR và steroid; phân biệt nấm–vi khuẩn cần soi tươi/nuôi cấy) từ PubMed/AAO; (3) quyết định tạp chí đích và định dạng trích dẫn của tạp chí đó.
