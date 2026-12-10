# MedGemma 2 E4B — Ophthalmology Phase 2 test on Kaggle (GPU T4 x2)

## Mục tiêu

Mở rộng pilot 11 ca (2026-12-04, Colab T4: 7/11 đúng — ảnh 3/6, MCQ 4/5) thành bộ
test phân tầng 135 ca để đánh giá MedGemma 2 E4B một cách có ý nghĩa thống kê
hơn, trên cùng một protocol (zero-shot, prompt cố định, temperature 0, một lần
chạy, không fine-tune). Bộ này dùng để viết báo cáo tiếng Việt dạng IMRaD.

Câu hỏi nghiên cứu: MedGemma 2 E4B đọc ảnh nhãn khoa và biện luận chẩn đoán/
điều trị chính xác tới mức nào so với ground truth, theo từng loại ảnh và từng
bệnh?

## Bộ test — 135 ca

| Modality | Tổng | Phân tầng |
|---|---|---|
| OCT | 35 | AMD 10, Normal 9, DME 8, ERM 4, RVO 4 |
| Loét giác mạc (slit-lamp) | 22 | Fungal 8, Bacterial 7, Herpes 6, Normal 1 |
| Đáy mắt (fundus photo) | 25 | Normal 8, Diabetic retinopathy 7, AMD 5, Glaucoma 5 |
| Thị trường (Humphrey) | 13 | Glaucoma arcuate 7, Hemianopia 4, Normal 2 |
| MCQ text | 30 | Tự soạn, đáp án A7 / B7 / C8 / D8 |
| Clinical vignettes | 10 | Chấm tay sau khi chạy |
| **Tổng** | **135** | **Pilot 11 ca nằm trong bộ này (`pilot_included=true`)** |

Danh mục đầy đủ: `phase2_manifest.csv` / `phase2_manifest.json` — mỗi ca có
`case_id, modality, disease_class, ground_truth, source_url, source_citation,
license, pilot_included, notes`. Notebook Kaggle nhúng toàn bộ danh mục này
trong cell tải ảnh, nên chỉ cần upload một file notebook duy nhất lên Kaggle.

### Vì sao không đủ 160 ca như kế hoạch ban đầu

Kế hoạch ban đầu (OCT 40 + giác mạc 30 + đáy mắt 30 + thị trường 20 + MCQ 30 +
vignette 10 = 160) vượt quá khoảng 120–150 ca đã chốt, và hai nhóm không tìm
đủ ảnh đơn đạt chuẩn:

- **Thị trường chỉ còn 13 ca (mục tiêu 20 → 15 tìm được → 13 giữ lại):**
  loại 2 ca "Normal" — `vf_normal_03` (bản in MD −4.47 dB, PSD 4.94 dB, tức
  là **không bình thường**, ground truth sai) và `vf_normal_04` (có khuyết nhỏ
  vùng trên, MD −1.92 dB, lại là ảnh composite 3 panel). Giữ một ground truth
  sai trong bộ test sẽ làm hỏng cả phép đánh giá, nên loại thẳng. Ảnh thị
  trường bình thường dạng printout đơn gần như không được công bố — đa số chỉ
  xuất hiện làm mắt đối chứng trong ảnh composite.
- **Giác mạc chỉ còn 22 ca (mục tiêu 30 → 25 tìm được → 22 giữ lại):**
  loại 3 ca Normal là ảnh composite nhiều panel (`cornea_normal_02` panel A,
  `cornea_normal_03` panel C, `cornea_normal_04` panel C) — muốn dùng phải
  crop đúng panel mà tọa độ crop chưa được kiểm chứng. 3 ca này được ghi lại
  dưới đây, mục "Ca đã loại / chờ xử lý", để làm sau, không đưa vào manifest.
  Chỉ còn 1 ca giác mạc Normal đạt chuẩn đơn ảnh.
- Tổng cuối **135 ca vẫn trong khoảng 120–150** đã chốt với người dùng.

## Nguồn dữ liệu + giấy phép

| Nguồn | Dùng cho | Giấy phép |
|---|---|---|
| OCTID (Gholami et al. 2018/2020) qua HF mirror `Reduanul1997/Repository_processed_dataset_OCTID` | OCT AMD, Normal | CC0 1.0 |
| OCTDL (Kulyabin et al., Sci Data 11, 365, 2024) qua HF mirror `Reduanul1997/Repository_processed_dataset_OCTDL` | OCT DME, ERM, RVO | CC-BY-4.0 |
| EyeRounds Atlas, Univ. of Iowa | Giác mạc, đáy mắt (1 ca), thị trường (2 ca) | CC BY-NC-ND 3.0 |
| Wikimedia Commons (NEI/NIH, Haggstrom, nhiều tác giả) | Đáy mắt, giác mạc | Public domain / CC0 / CC BY(-SA) 2.0–4.0 (ghi từng ca trong manifest) |
| PMC open-access (Cureus, J Fungi, Clin Ophthalmol, v.v.) qua NCBI CDN | Giác mạc, đáy mắt, thị trường | CC BY 4.0 / CC BY-NC (ghi từng ca) |
| CDC PHIL | Giác mạc nấm (1 ca) | Public domain (US govt) |
| King's College London eHealth, EyeGuru | Thị trường glôcôm (3 ca) | Không rõ (ghi "Unknown" trong manifest) |
| MCQ + vignette | Tự soạn, đáp án kiểm tra theo kiến thức chuẩn (AAO BCSC) | n/a |

**Cảnh báo giấy phép (ghi trong manifest, cột `license`/`notes`):**
- `cornea_bacterial_07` (Exp Eye Res 2021) và `fundus_glaucoma_04` (Br J
  Ophthalmol 1998) là bản thảo tác giả trong PMC, **chưa xác nhận quyền tái sử
  dụng** — dùng để test nội bộ được, nhưng **kiểm chứng lại trước khi công bố
  lại ảnh** trong báo cáo/bài báo.
- Ảnh EyeRounds là CC BY-NC-ND (không phái sinh) — crop ảnh có thể bị coi là
  phái sinh; bộ này không crop ảnh nào.
- Không dùng ảnh bệnh nhân thật; toàn bộ là ảnh đã công bố, đã ẩn danh.

## Cách chạy trên Kaggle

1. Kaggle → New Notebook → Upload `medgemma2_e4b_kaggle_phase2.ipynb`.
2. Settings (thanh bên phải): **Accelerator → GPU T4 x2**, **Internet → ON**.
   (Ollama mặc định dùng 1 GPU T4; card thứ hai không được dùng.)
3. **Save & Run All** (chạy nền được, đóng trình duyệt vẫn chạy tiếp).
4. Sau khi chạy xong, tải về từ `/kaggle/working/results/`:
   `medgemma2_e4b_phase2_results.json` và `.csv`.
5. Chấm tay 95 ca ảnh + 10 vignette: đọc cột `raw_output`, so với
   `ground_truth`, điền cột `correct` trong CSV. MCQ đã chấm tự động.

**Thời gian ước tính:** cài Ollama ~5 phút + pull model ~5–10 phút (6,6 GB) +
~95 ảnh × ~2–5 giây suy luận + tải ảnh ~5 phút + text ~2 phút.
**Tổng ~40–60 phút, ~1 giờ quota GPU Kaggle.**
Kiểm tra quota trước khi chạy: Kaggle cho ~30 giờ GPU/tuần, 1 session tối đa
12 giờ. **Lưu ý: quota Kaggle dùng chung với MED-RAG** (embed/Docling) — kiểm
tra số giờ còn lại trước khi chạy, đừng chạy chồng lên lịch embed/Docling đã
đặt.

## Phương pháp (ghi vào phần Methods của báo cáo)

- Model: `medgemma2` trên Ollama (E4B, 4-bit, ~6,6 GB). Không dùng bản BF16
  (~18 GB, không vừa một T4 16 GB). Không cần Hugging Face token.
- Zero-shot, một lần chạy duy nhất, temperature 0, prompt tiếng Anh cố định
  theo từng loại ảnh (không prompt riêng theo từng ca — prompt riêng theo ca
  sẽ làm rò rỉ ground truth). Vignette và MCQ dùng prompt cố định tương tự.
- **Ba chi tiết bắt buộc (rút ra từ pilot, nếu bỏ sẽ hỏng kết quả):**
  1. Cài `zstd` trước Ollama (`apt-get install -y zstd`) — installer Ollama
     lỗi nếu thiếu.
  2. Mọi lần gọi Ollama đều set `'think': False` — mặc định Ollama
     `medgemma2` bật thinking, ăn hết ngân sách `num_predict` và trả về
     response rỗng (pilot lần đầu MCQ 0/5 vì lỗi này).
  3. Ảnh PMC lấy qua URL NCBI CDN (`cdn.ncbi.nlm.nih.gov/pmc/blobs/...`),
     không lấy qua URL trang bài báo PMC (trả về trang HTML reCAPTCHA).
- Notebook tự validate ảnh bằng PIL trước khi suy luận; ảnh tải lỗi được ghi
  vào `failed_downloads`, bỏ qua ở bước suy luận và ghi rõ trong file kết
  quả (không chạy ngầm, không điền số 0 lặng lẽ).
- Kết quả lưu với cột: `case_id, modality, disease_class, pilot_included,
  ground_truth, model_answer, correct, raw_output, latency_s`.

## Kế hoạch đánh giá (tính từ file kết quả, KHÔNG phải từ dữ liệu train)

- **Chính:** độ chính xác (accuracy) theo từng modality (OCT / giác mạc /
  đáy mắt / thị trường / MCQ), kèm khoảng tin cậy 95% (Wilson).
- **Theo bệnh:** sensitivity / specificity từng bệnh khi n cho phép; ma trận
  nhầm lẫn (confusion matrix) cho OCT (5 lớp), giác mạc (5 lớp), đáy mắt
  (4 lớp).
- **Lỗi hệ thống:** tỷ lệ hallucination (nêu dấu hiệu không có trong ảnh),
  tỷ lệ bỏ sót dấu hiệu (missed sign), và các nhầm lẫn lặp lại — đặc biệt
  kiểm tra lại 3 lỗi của pilot: thiên lệch "bacterial" ở loét giác mạc,
  bỏ sót AMD trên OCT, nhầm dendritic herpes ↔ fungal.
- **Pilot subset:** so sánh 11 ca pilot trong Phase 2 với kết quả pilot gốc
  (cùng prompt, cùng model, khác nền tảng Colab → Kaggle) như một kiểm tra
  tái lập được.
- **Hiệu năng:** latency trung bình/trung vị/tối đa theo modality; VRAM
  (T4 16 GB, Ollama 4-bit).
- **Vignette:** chấm tay theo thang: chẩn đoán đúng/sai + điều trị đầu tay
  đúng/sai + có chống chỉ định nguy hiểm không (ví dụ kê steroid khi nghi
  herpes/nấm).

## Kiểm chứng URL ảnh (ngày 2026-12-04)

- 4 agent chuyên trách kiểm chứng từng URL: `curl -I` HTTP 200 + tải về +
  mở bằng PIL + xem bằng mắt để đối chiếu ground truth. Toàn bộ 95 ảnh trong
  manifest đều qua bước này.
- Người ráp (assembler) kiểm chứng độc lập lại: **70/95 OK** (toàn bộ OCT,
  giác mạc PMC/EyeRounds, thị trường, đáy mắt PMC/EyeRounds).
- **25 URL còn lại đều là Wikimedia `Special:FilePath`**: lần kiểm chứng lại
  song song (8 luồng) của assembler bị timeout ở bước HEAD trên
  `commons.wikimedia.org` (nhiều khả năng bị throttle), **không phải 404 hay
  ảnh lỗi** — các agent chuyên trách đã kiểm chứng từng URL này bằng
  `curl -IL` (200) + PIL trước đó, và 2 ca pilot trong số đó
  (`fundus_normal`, `cornea_herpes`) đã được kiểm chứng từ pilot. Log chi
  tiết: `verification_log.json`. **Trước ngày chạy Kaggle, nên kiểm chứng lại
  25 URL Wikimedia này một lần nữa (tuần tự, không song song); notebook cũng
  tự validate PIL và sẽ bỏ qua + log bất kỳ ảnh nào tải lỗi.**
- File `verification_log.json` ghi lại kết quả kiểm chứng lại của assembler.

## Ca đã loại / chờ xử lý (KHÔNG có trong manifest — đừng dùng lại khi chưa xử lý)

| Ca | Lý do loại |
|---|---|
| `vf_normal_03` (Cureus PMC12956486 Fig 2) | Bản in MD −4.47 dB, PSD 4.94 dB — không phải thị trường bình thường; ground truth sai |
| `vf_normal_04` (Am J Ophthalmol Case Rep PMC12013393 Fig 1) | Mắt trái có khuyết nhỏ vùng trên (MD −1.92, PSD 4.33), lại là composite 3 panel (đáy mắt + OCT + thị trường) |
| `cornea_normal_02` (Ophthalmology 2013, PMC3575640 Fig 1) | Composite 9 panel, chỉ panel A là giác mạc bình thường — cần crop, tọa độ chưa kiểm chứng; bản thảo AAO, quyền tái sử dụng chưa rõ |
| `cornea_normal_03` (Mol Vis 2010, PMC2994734 Fig 1) | Composite 7 panel, chỉ panel C là giác mạc bình thường — cần crop |
| `cornea_normal_04` (Cureus 2024, PMC10784714 Fig 1) | Composite 3 panel, panel C là giác mạc đã lành sau herpes — không phải "bình thường nguyên vẹn" |
| Wikimedia `File:Humphrey visual field.JPG` | Ảnh chụp cái máy đo thị trường, không phải bản in thị trường (bài học từ pilot) |
| AAO thumbnails thị trường | Chỉ là thumbnail 300×123, chữ số quá nhỏ |

## Giới hạn — đọc trước khi kết luận

- Tất cả ảnh OCT là **224×224 đã xử lý** (resize + denoise + CLAHE) từ mirror
  HF, không phải OCT full-res. Ảnh gốc full-res chỉ có trong file ZIP
  (OCTDL Zenodo 398,6 MB; OCTID Borealis) — không có URL từng file để kiểm
  chứng riêng.
- Một số ảnh là **composite nhiều panel** (ghi trong cột `notes`); một số ảnh
  đáy mắt/giác mạc có watermark, mũi tên chú thích, hoặc là ảnh sau laser
  (không phải bệnh chưa điều trị) — đã ghi rõ từng ca, phân tích nhạy cảm
  (sensitivity analysis) nên loại các ca này ra rồi tính lại.
- Hai lớp rất nhỏ, không đủ sức mạnh thống kê: giác mạc Normal n=1, thị
  trường Normal n=2 — **không báo cáo sensitivity riêng cho hai lớp này**,
  chỉ báo cáo gộp trong modality.
- Cùng một mắt ở 2 thời điểm: `cornea_fungal_02`/`_03` là cùng một mắt (trước/
  sau); `cornea_bacterial_05` là 1 bệnh nhân ngày 0/ngày 1 — ghi nhận là
  không độc lập hoàn toàn.
- Chạy một lần duy nhất (single run), temperature 0, zero-shot; không có
  khoảng tin cậy cho từng ca đơn lẻ. Không fine-tune trên bộ test này — nếu
  fine-tune sau này, phải dùng tập train riêng.
- Model trả lời bằng tiếng Anh; chấm tay bằng tiếng Việt/Anh theo ground
  truth trong manifest. **Nghiên cứu thôi, không dùng để chẩn đoán hay điều
  trị.**

## Còn thiếu trước khi chạy

- [ ] Kiểm tra quota GPU Kaggle còn lại (dùng chung với MED-RAG) — chưa chạy
      thì chưa trừ quota.
- [ ] Kiểm chứng lại 25 URL Wikimedia (tuần tự) vào ngày chạy.
- [ ] Người dùng duyệt danh mục ca trong `phase2_manifest.csv` (đặc biệt các
      ca gắn cờ trong cột `notes`).
- [ ] Sau khi chạy: chấm tay 95 ảnh + 10 vignette, điền cột `correct`.
