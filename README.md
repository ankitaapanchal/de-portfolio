# Data Engineering Portfolio

Building production-style data pipelines for finance data.

## Day 1 – Crypto Market Data Pipeline
- Extracts top 50 coins from the CoinGecko API
- Saves raw data to Parquet (ELT approach)
- Handles timeouts, HTTP errors, and network failures

### Technologies
Python, pandas, requests, pyarrow


## Day 2 – Making the Pipeline More Reliable
In Day 2, I improved my cryptocurrency data pipeline by adding production-style Python practices.

### Improvements
- **Logging:** Added INFO, WARNING, and ERROR logs to track pipeline execution and failures.
- **Retry handling:** Added selective retries for temporary network failures and retryable HTTP status codes, using exponential backoff.
- **Configuration management:** Moved the API URL and number of records into a `.env` file.
- **Object-oriented programming:** Created a `CryptoExtractor` class to organize API extraction logic.
- **Append-only raw storage:** Saved each pipeline run as a separate timestamped Parquet file in `data/raw/`.
- **Data quality validation:** Added a check to stop the pipeline if the API returns no records.

### Testing
- Ran the pipeline three times and checked that three separate raw Parquet files were created.
- Tested a 404 response to confirm that permanent errors are not retried.
- Tested a network failure to verify exponential retry delays of 2, 4, and 8 seconds.

### Run it
```bash
pip install -r requirements.txt
cp .env.example .env
python pipeline.py
```

### Technologies
Python, Requests, pandas, PyArrow, python-dotenv, Git, and GitHub.


## Day 3 – SQL for Data Engineering with DuckDB

### Project Overview
In Day 3, I used **DuckDB and SQL** to explore the cryptocurrency data collected by my Python data pipeline. The pipeline stores historical cryptocurrency snapshots as Parquet files in the `data/raw/` directory.
I created SQL queries to analyze the collected data, compare cryptocurrency prices across snapshots, identify the latest prices, rank cryptocurrencies by market capitalization, and check for duplicate records.

### Technologies Used
- Python
- DuckDB
- SQL
- Parquet
- Git and GitHub

### Project Structure

```text
de-portfolio/
│
├── data/
│   └── raw/
│       ├── crypto_<timestamp>.parquet
│       └── ...
│
├── explore.py
├── pipeline.py
├── requirements.txt
├── README.md
└── .gitignore
```
Each pipeline execution creates a separate timestamped Parquet file.

### Setup and Execution
1. Activate the virtual environment:
   ```bash
   source .venv/bin/activate
   ```
2. Install DuckDB:
   ```bash
   pip install duckdb
   ```
3. Run the SQL exploration script (make sure `data/raw/` contains Parquet files from the pipeline):
   ```bash
   python explore.py
   ```

The script uses DuckDB to read all Parquet files from the `data/raw/` directory.


## Day 4 – Data Modeling with DuckDB

### Project Overview
In Day 4, I used **DuckDB and SQL** to organize the raw cryptocurrency data collected by my Python data pipeline into structured tables. I learned the **Medallion Architecture** and created a staging table, a dimension table (`dim_coin`), and a fact table (`fct_prices`). I joined fact and dimension tables, defined table grain, checked for duplicate records, and calculated average cryptocurrency prices per day.

### Project Structure

```text
de-portfolio/
│
├── data/
│   ├── raw/
│   │   ├── crypto_<timestamp>.parquet
│   │   └── ...
│   │
│   └── warehouse/
│       └── finance.duckdb
│
├── model.py
├── pipeline.py
├── requirements.txt
├── README.md
└── .gitignore
```

The raw cryptocurrency snapshots are stored as separate Parquet files. DuckDB reads these files and creates structured tables in `finance.duckdb`.

### Setup and Execution
```bash
source .venv/bin/activate
python model.py
```

### SQL Exercises
- **JOIN:** Combined `fct_prices` and `dim_coin` to retrieve cryptocurrency details and prices.
- **Grain Test:** Checked for duplicate records using `GROUP BY` and `HAVING`.
- **Daily Analytics:** Calculated average cryptocurrency prices per day using `DATE_TRUNC()` and `AVG()`.


## Day 5 – Dockerizing the Pipeline

### Project Overview
In Day 5, I packaged the crypto pipeline into a **Docker image** so it runs the same way on any machine, regardless of the local Python setup. The container reads its configuration at run time and writes its output to a folder on my Mac through a volume mount.

### What I Built
- **`Dockerfile`:** Based on `python:3.12-slim`. Installs dependencies first, then copies the code, to take advantage of Docker layer caching.
- **`.dockerignore`:** Keeps `.venv/`, `data/`, `.git/`, `.env`, and `__pycache__/` out of the image, so no secrets or local data are baked in.
- **Run-time configuration:** Settings are passed with `--env-file .env` instead of being stored in the image.
- **Volume mount:** `data/` on my Mac is linked to `/app/data` in the container, so the Parquet output survives after the container stops.

### Run it
```bash
docker build -t crypto-pipeline .
docker run --rm --env-file .env -v "$(pwd)/data:/app/data" crypto-pipeline
ls data/raw
```

### Key Concepts
- **Image vs container:** an image is a read-only blueprint; a container is a running instance of it.
- **Layer caching:** `requirements.txt` is copied and installed before the code, so code edits don't trigger a full dependency reinstall.
- **Secrets:** never baked into the image; injected at run time through environment variables.
- **`--rm`:** removes the container automatically when it finishes.

### Technologies
Docker, Python 3.12, pandas, PyArrow, requests, python-dotenv