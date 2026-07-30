# Day 10 - Data Pipeline And Data Observability

Chào các bạn đến với bài lab Day 10.

Mục tiêu của bài này là xây dựng một ETL pipeline nhỏ nhưng đầy đủ cho một hệ thống RAG:

- Lấy dữ liệu học thuật từ nguồn bên ngoài
- Làm sạch và chuẩn hóa thành cleaned dataset
- Tạo embedding và nạp vào ChromaDB
- Xây agent để trả lời câu hỏi trên bộ dữ liệu
- Đánh giá chất lượng của agent trước và sau khi dữ liệu bị corrupt
- Tạo báo cáo data quality, freshness và metrics comparison

Cấu trúc chính:

- `src/core/`: config và utility dùng chung
- `src/ingestion/`: load source, clean, corrupt data
- `src/retrieval/`: embeddings, vector store, LLM providers, agent
- `src/evaluation/`: test set và scoring
- `src/observability/`: quality checks, freshness, reports
- `src/pipelines/`: flow baseline và flow corruption
- `script/`: entrypoint để chạy lab
- `data/`: nơi chứa artifact đầu ra

Tài liệu hướng dẫn:

- [Guide.md](Guide.md)
- [Rubric.md](Rubric.md)

Gợi ý cách bắt đầu:

```bash
uv sync
uv run python script/run_phase1.py
```

Nếu dùng `pip` thay vì `uv`, các bạn có thể cài bằng:

```bash
pip install -r requirements.txt
```

Nếu code chưa chạy được thì đó là bình thường. Các bạn cần hoàn thành các file pseudo-code trước, sau đó mới có thể chạy end-to-end.

## CLI options

Cả hai entrypoint đều nhận thêm flag để reproduce dễ hơn mà không cần sửa `.env`:

```bash
uv run python script/run_phase1.py --help
uv run python script/run_corruption_flow.py --help
```

Ví dụ:

```bash
# Refetch raw data từ Crossref thay vì dùng cache, và bật RAGAS
uv run python script/run_phase1.py --refresh-source --run-ragas

# Chạy corruption flow với provider/model khác mà không cần đổi .env
uv run python script/run_corruption_flow.py --provider gemini --model gemini-2.5-flash
```

## Chạy test

Bộ unit test bao phủ các hàm thuần (cleaning, corruption, metrics, quality, testset, config, reporting)
mà không cần gọi API bên ngoài hay LLM:

```bash
uv run pytest tests/ -q
```

Hoặc dùng `pip`:

```bash
pip install pytest
pytest tests/ -q
```
