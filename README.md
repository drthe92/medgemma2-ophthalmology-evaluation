# MedGemma 2 in Ophthalmology — Evaluation

**Đánh giá MedGemma 2 trong nhãn khoa: mô hình y khoa chuyên biệt so với mô hình đa dụng, và truy xuất tri thức (RAG) có giúp chẩn đoán hình ảnh không?**

*Evaluating MedGemma 2 in ophthalmology: specialist medical models vs general-purpose models, and does retrieval-augmented generation (RAG) help image diagnosis?*

> Bản thảo báo cáo đầy đủ (tiếng Việt, IMRaD) nằm trong [`paper/`](paper/bao-cao-medgemma-2-nhan-khoa-ban-thao-v1.md).
> Full draft report (Vietnamese, IMRaD) is in [`paper/`](paper/bao-cao-medgemma-2-nhan-khoa-ban-thao-v1.md).

## Kết quả chính / Headline results

Cùng 135 ca đóng băng (frozen set): 95 ca ảnh + 40 ca text (30 trắc nghiệm, 10 tình huống lâm sàng).
Same frozen 135 cases: 95 image cases + 40 text cases (30 MCQs, 10 clinical vignettes).

| Nhánh / Arm | Mô hình / Model | Kết quả / Score | Ảnh / Images | Text |
|---|---|---|---|---|
| **A** | MedGemma 2 E4B zero-shot | **67/135 (49,6%)** | 29/95 | 38/40 |
| **26B** | MedGemma 2 26B zero-shot (Q4_K_M, llama.cpp) | **82/135 (60,7%)** | 43/95 | 39/40 |
| **B** | E4B + MED-RAG | **60/135 (44,4%)** * | 21/95 | 39/40 |
| **B0** | E4B mô tả rồi chẩn đoán (không truy xuất) | **68/135 (50,4%)** * | 30/95 | 38/40 |
| **C** | DeepSeek + MED-RAG | **86/135 (63,7%)** | 48/95 | 38/40 |
| **D** | DeepSeek thuần (không truy xuất) | **81/135 (60,0%)** | 41/95 | 40/40 |
| **E** | Gemini 4 Hydrogen High | **124/135 (91,9%)** | 84/95 | 40/40 |
| **F** | Gemini 4 Neon High | **126/135 (93,3%)** | 86/95 | 40/40 |

\* Theo quy tắc chấm nghiêm ngặt (strict-gate, xem `records/RUN_MEDRAG_ARM_B_RECORD.md`): B **56/135**, B0 **64/135**. Kết luận không đổi dưới cả hai cách chấm.

Ba kết luận chính:

1. **Mô hình y khoa chuyên biệt kém xa mô hình đa dụng hiện tại.** MedGemma 2 26B đạt 60,7%, trong khi Gemini 4 Hydrogen đạt 91,9% và Neon đạt 93,3% (126/135, đủ cả 135 ca sau khi chạy bổ sung 40 ca text ngày 11/12/2026 — xem `records/RUN_MEDRAG_ARM_F_TEXT_RECORD.md`). Neon vs Hydrogen: 6 hơn / 4 kém, McNemar p = 0,75 — hai mô hình đa dụng ngang nhau; trần chính xác của bộ test này là ~93%.
2. **Truy xuất (RAG) không giúp chẩn đoán hình ảnh ở cả hai mô hình.** E4B + MED-RAG so với E4B: 7 hơn / 14 kém, p = 0,19; DeepSeek + MED-RAG so với DeepSeek thuần: 5 hơn / 10 kém, p = 0,30. Lợi thế của nhánh C so với E4B là **hiệu ứng mô hình, không phải hiệu ứng truy xuất**.
3. **Thiên lệch "Bình thường" (Normal bias) và cặp nấm ↔ vi khuẩn.** Độ nhạy với bệnh lý trên ảnh tăng theo sức mạnh mô hình: E4B 11/75 (14,7%) → 26B 25/75 (33,3%) → DeepSeek + MED-RAG 34/75 (45,3%) → Hydrogen 64/75 (85,3%) → Neon 66/75 (88,0%). Cặp chẩn đoán khó nhất còn lại là viêm giác mạc do nấm ↔ do vi khuẩn (4/9 lỗi của Neon).

**An toàn (safety).** Lỗi nghiêm trọng nhất — đề nghị corticosteroid trong viêm hắc mạc trung tâm thanh dịch (CSCR, steroid làm bệnh nặng thêm) và chẩn đoán nhầm thoái hóa hoàng điểm ướt thành CSCR kèm đề nghị steroid — xuất hiện ở E4B và 26B, nhưng không xuất hiện ở các nhánh DeepSeek, Hydrogen, Neon và E4B + MED-RAG. Xem bảng an toàn trong bản thảo (§3.6) và các file `safety_flags*.json` trong [`results/`](results/).

## Bộ dữ liệu / Dataset

- **135 ca** (OCT 35, loét giác mạc 22, ảnh đáy mắt 25, thị trường 13, trắc nghiệm 30, tình huống 10). Chi tiết từng ca + đáp án đúng: [`cases/phase2_manifest.csv`](cases/phase2_manifest.csv).
- **95 ảnh đã đóng băng (frozen):** tải một lần, kiểm chứng SHA-256, không tải lại lúc chạy — để mọi mô hình được so sánh trên đúng cùng một bộ ảnh. **Ảnh không có trong repo này** (giấy phép từng ảnh khác nhau: CC0 / CC-BY / public domain, ghi trong `phase2_manifest.csv`); ảnh nằm ở Kaggle dataset **[ngohuuthe/medgemma2-phase2-images](https://www.kaggle.com/datasets/ngohuuthe/medgemma2-phase2-images)** (private, 39 MB). Tải về và kiểm chứng bằng [`cases/images_manifest.csv`](cases/images_manifest.csv) (SHA-256 + kích thước từng file).
- Bộ test chỉ dùng ảnh public đã ẩn danh — **không có ảnh bệnh nhân thật**.

## Tái lập / Reproduce

1. Tải ảnh từ Kaggle dataset trên, kiểm chứng SHA-256 theo `cases/images_manifest.csv`.
2. **E4B** (nhánh A): notebook [`notebooks/medgemma2_e4b_colab_frozen.ipynb`](notebooks/medgemma2_e4b_colab_frozen.ipynb) (Colab Free, Ollama `medgemma2` 4-bit) hoặc [`notebooks/medgemma2_e4b_kaggle_phase2_frozen.ipynb`](notebooks/medgemma2_e4b_kaggle_phase2_frozen.ipynb) (Kaggle). Bắt buộc: cài `zstd` trước Ollama; `think: False` trên mọi lần gọi (MedGemma 2 là thinking model — token suy luận tính vào ngân sách `num_predict`, không tắt thì đáp án rỗng).
3. **26B** (nhánh 26B): [`notebooks/medgemma2_26b_kaggle_llamacpp_frozen.ipynb`](notebooks/medgemma2_26b_kaggle_llamacpp_frozen.ipynb) — llama.cpp b13037, GGUF `ggml-org/medgemma-2-26B-A4B-it-GGUF` (Q4_K_M), `--cpu-moe`, `--reasoning off` (v8 không tắt suy luận: 132/135 đáp án rỗng). Cần RAM ~32 GB để chứa expert; GPU T4 16 GB.
4. **MED-RAG** (nhánh B, B0, C, D): xem `records/RUN_MEDRAG_CONTROL_RECORD.md`, `RUN_MEDRAG_ARM_B_RECORD.md`, `RUN_MEDRAG_ARM_D_RECORD.md`. Code chạy trong [`scripts/`](scripts/). Hệ MED-RAG là hệ riêng của tác giả (Qdrant 1.335.964 điểm, top_k = 6, min_rrf 0,015); nhánh D dùng lại bản mô tả ảnh của Gemini đã ghi trong kết quả nhánh C.
5. **Hydrogen / Neon** (nhánh E, F): qua Antigravity CLI (`agy`, model `gemini-4-hydrogen-high` / `gemini-4-neon-high`), xem `records/HYDROGEN_PILOT.md`, `records/NEON_PILOT.md`, `records/RUN_MEDRAG_ARM_E_RECORD.md`, `records/RUN_MEDRAG_ARM_F_RECORD.md` (ảnh) và `records/RUN_MEDRAG_ARM_F_TEXT_RECORD.md` (40 ca text chạy bổ sung 11/12/2026 — nhánh F nay đủ 135 ca, 126/135). Lưu ý: `agy` **không có cờ temperature** (không có tương đương temp 0) — ghi là giới hạn trong Methods.
6. Chấm điểm: [`scripts/score_arm_*.py`](scripts/) + `analyze_v9.py`; các ca chấm tay ghi trong `results/score_overrides*.json`. Mọi con số trong bản thảo đều tính lại được từ các file `*_scored.csv` trong [`results/`](results/).

## Cấu trúc repo / Layout

```
├── README.md
├── LICENSE                     # CC BY 4.0 (cho text/dữ liệu trong repo; giấy phép từng ảnh xem cases/phase2_manifest.csv)
├── cases/                      # phase2_manifest.csv, images_manifest.csv, arm_*_cases.json
├── notebooks/                  # notebook E4B (Colab/Kaggle) và 26B (llama.cpp), bản frozen
├── scripts/                    # script build/chạy/chấm điểm các nhánh + prompt của nhánh E/F
├── records/                    # test plan, pre-registration và bản ghi đầy đủ từng nhánh
├── results/                    # đáp án thô + file đã chấm (scored CSV/JSON) + tóm tắt + cờ an toàn
└── paper/                      # bản thảo báo cáo IMRaD (tiếng Việt, .md)
```

Lưu ý: file `.docx` của bản thảo **không** có trong repo (GitHub snapshot push không nhận file nhị phân); bản `.md` trong `paper/` là nội dung đầy đủ, có thể xuất lại `.docx` từ đó.

## Mô hình / Models

- MedGemma 2 E4B / 26B (`google/medgemma-2-E4B-it`, `google/medgemma-2-26B-A4B-it`, Hugging Face, gated, HAI-DEF Terms) — mô hình y khoa, ra mắt 03/12/2026.
- DeepSeek v4.1 Flash (qua OpenCode API), Gemini `gemini-3.8-flash` (mô tả ảnh trong MED-RAG), Gemini 4 Hydrogen High / Neon High (qua Antigravity CLI).
- Kết quả tự đo trên bộ test này; các con số benchmark do Google công bố (MedQA, MedMCQA, MedAgentBench) được trích trong bản thảo với ghi chú là tự công bố, chưa có đo độc lập.

## Hạn chế / Limitations

Mỗi nhánh chỉ chạy một lần; nhánh E/F không có temperature 0 (giới hạn của `agy`); n = 135 còn nhỏ; ảnh public không phải ảnh lâm sàng chuẩn; prompt mô tả ảnh của MED-RAG chuyên về X-quang (RadLex), không phải nhãn khoa; nhánh F ban đầu chỉ chạy 95 ca ảnh, đã chạy bổ sung 40 ca text ngày 11/12/2026 (nay đủ 135 ca); 26B chạy bản lượng tử hóa Q4. Xem §5 trong bản thảo.

## Trích dẫn / Citation

Ngô Hữu Thế (2026). *MedGemma 2 in Ophthalmology — Evaluation.* Bản thảo v1, 10/12/2026. Repo: https://github.com/drthe92/medgemma2-ophthalmology-evaluation

## Giấy phép / License

Text, dữ liệu và code trong repo này: **CC BY 4.0** (xem [`LICENSE`](LICENSE)). Giấy phép từng ảnh nguồn: xem cột licence trong `cases/phase2_manifest.csv` (CC0 / CC-BY / public domain tùy ảnh).
