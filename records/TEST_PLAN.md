# MedGemma 2 E4B — Ophthalmology pilot test on Colab Free T4

## Mục tiêu

Pilot nhỏ (không phải benchmark): xem MedGemma 2 E4B có đọc được ảnh nhãn khoa
(OCT, loét giác mạc, thị trường, đáy mắt) và trả lời câu hỏi biện luận hay không,
trước khi quyết định có test tiếp bản 26B MoE hay không.

## Phần cứng & mô hình

- **Colab Free, GPU T4 16 GB.** Mở notebook, Runtime → Change runtime type → T4 GPU → Run all.
- **Model:** `medgemma2` trên Ollama (tag mặc định = E4B, ~6.6 GB, 4-bit).
- **Vì sao không dùng BF16:** E4B BF16 cần ~18 GB VRAM, không vừa T4 16 GB.
  Bản Ollama 4-bit (~6.6 GB) vừa. Không cần Hugging Face token/key gì cả —
  Ollama tự mirror weights, server chạy local trên Colab.
- **Thời gian ước tính:** cài Ollama ~1 phút, `ollama pull medgemma2` ~5–10 phút
  (6.6 GB), mỗi ca ảnh ~1–2 phút. Tổng ~20–30 phút cho 11 ca.

## Cách chạy

1. Upload `medgemma2_e4b_colab_test.ipynb` lên Colab (File → Upload notebook).
2. Runtime → Change runtime type → **T4 GPU** → Save.
3. Runtime → Run all. Đợi cell pull model xong mới chạy các cell sau.
4. Kết quả lưu trong Colab tại `results/medgemma2_e4b_results.json` và
   `results/medgemma2_e4b_results.csv` — tải về sau khi chạy xong.
5. Chấm tay 6 ca ảnh: đọc cột `raw_output`, so với ground truth bên dưới,
   điền cột `correct` trong CSV. 5 câu MCQ text đã được chấm tự động.

## Các ca test (6 ảnh + 5 MCQ)

| case_id | Loại | Ground truth | Nguồn |
|---|---|---|---|
| oct_amd | OCT hoàng điểm | AMD | OCTID (Kulyabin et al., Sci Data 2024), HF `Reduanul1997/Repository_processed_dataset_OCTID`, `images/AMD/AMRD1.jpeg` |
| oct_normal | OCT hoàng điểm | Normal | OCTID, cùng dataset, `images/Normal/NORMAL10.jpeg` |
| cornea_fungal | Slit-lamp | Fungal keratitis | Oman J Ophthalmol 2013;6(2):122–126, PMC3779411 Fig. 2 |
| cornea_herpes | Slit-lamp + fluorescein | Herpes simplex dendritic ulcer | Wikimedia Commons, `File:Dendritic_corneal_ulcer.jpg` |
| vf_glaucoma | Humphrey VF | Glaucoma — superior arcuate scotoma (POAG, mắt trái) | EyeRounds, Univ. of Iowa, CC BY-NC-ND 3.0 |
| fundus_normal | Fundus photo | Normal retina | Wikimedia Commons, NEI (public domain), `File:Fundus photograph-normal retina EDA06.JPG` |
| mcq1–mcq5 | Text MCQ A–D | Đáp án: mcq1=C, mcq2=B, mcq3=B, mcq4=C, mcq5=C | Tự soạn theo kiến thức chuẩn (xem notebook) |

## Kiểm chứng URL ảnh (curl -I, ngày 2026-12-04, từ máy này)

| URL | Kết quả |
|---|---|
| `huggingface.co/datasets/Reduanul1997/.../images/AMD/AMRD1.jpeg` | **200** (redirect sang HF CDN) |
| `huggingface.co/datasets/Reduanul1997/.../images/Normal/NORMAL10.jpeg` | **200** |
| `pmc.ncbi.nlm.nih.gov/articles/instance/3779411/bin/OJO-6-122-g002.jpg` | **200** (301 → cdn.ncbi.nlm.nih.gov, image/jpeg, 28 083 B) |
| `commons.wikimedia.org/wiki/Special:FilePath/Dendritic_corneal_ulcer.jpg` | **200** (→ upload.wikimedia.org, 853×788) |
| `webeye.ophth.uiowa.edu/eyeforum/atlas/photos/inf-notch/inf-notch-NFL-defect-HVF.PNG` | **200** (image/png, 821×453) |
| `commons.wikimedia.org/wiki/Special:FilePath/Fundus_photograph-normal_retina_EDA06.JPG` | **200** (→ upload.wikimedia.org, 900×630) |

Tất cả 6 ảnh đã được tải về máy này và **xem bằng mắt để đối chiếu ground truth**:
OCT AMD thấy RPE gồ ghề, OCT normal đường viền hoàng điểm trơn, ảnh nấm đúng
panel (a) thâm nhiễm trung tâm + panel (b) sợi nấm + (c) cấy, herpes đúng hình
dendritic nhuộm fluorescein, thị trường đúng superior arcuate scotoma, đáy mắt
bình thường.

### URL đã thay thế (ghi chú)

- **PMC1860237 Fig. 1 (Br J Ophthalmol, Humphrey VF)** — ban đầu định dùng,
  nhưng không lấy được file ảnh trực tiếp: các tên file `bin/...` đoán thử đều
  404, EuropePMC cũng không truy cập được từ máy này (curl trả 000).
  → **Thay bằng ảnh HVF của EyeRounds (Iowa)** ở trên, ground truth tương đương
  (superior arcuate scotoma, POAG).
- **Wikimedia `File:Humphrey visual field.JPG`** — curl 200 nhưng khi xem ảnh
  thì đó là **ảnh chụp cái máy Humphrey**, không phải bản in thị trường.
  → **Loại**, không dùng.
- **AAO `visual-field-19`** — curl 200 nhưng chỉ là thumbnail cắt xén 300×123,
  chữ số quá nhỏ → không dùng, giữ ảnh EyeRounds.

## Giới hạn — đọc trước khi kết luận

- **Đây là test E4B (dense), KHÔNG phải test 26B MoE.** Ollama không expose
  các tuỳ chọn offload MoE của llama.cpp (vd `--n-cpu-moe`); muốn test kiểu
  "chỉ nạp 4B active vào VRAM, còn lại để trên RAM thường" thì phải dùng
  llama.cpp trực tiếp với bản 26B MoE, không làm được qua Ollama và không làm
  được trên Colab Free T4 (xem ghi chú cuối).
- **n = 1 mỗi lớp** — 6 ảnh chỉ để thăm dò định tính, không được trích dẫn
  thành "độ chính xác" của model.
- OCT trong dataset HF này chỉ là **ảnh 224×224 đã xử lý**, không phải OCT
  full-res; ảnh nấm là **hình composite 3 panel** (panel a mới là slit-lamp).
- Model trả lời bằng tiếng Anh, temperature 0, max 300 tokens/ảnh.
- **Nghiên cứu thôi, không dùng để chẩn đoán hay điều trị.**

## Ghi chú về câu hỏi offload MoE (để test 26B sau này)

Bản 26B MoE có 25,2 tỉ tham số nhưng chỉ ~3,8 tỉ active/token. Về lý thuyết có
thể để toàn bộ expert weights trên RAM/CPU và chỉ offload expert đang active
lên VRAM (llama.cpp hỗ trợ qua `--n-cpu-moe` / `--offload-kqv` và
`--n-gpu-layers` thấp). Nhưng: (1) Ollama không cho chỉnh các cờ này;
(2) chạy kiểu đó trên Colab Free sẽ rất chậm (PCIe + RAM Colab ~12 GB cũng
không đủ chứa 26B ở BF16 ~50 GB, phải dùng bản GGUF Q4 ~17,5 GB + RAM lớn);
(3) vì vậy test 26B MoE cần GPU 80 GB hoặc máy có RAM ≥ 32 GB + bản lượng tử
hoá, không nằm trong phạm vi của bộ test E4B này.
