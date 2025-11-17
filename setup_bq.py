import os
import random
import datetime
from google.cloud import bigquery
import pandas as pd

# Configuration
PROJECT_ID = os.environ.get(
    "GOOGLE_CLOUD_PROJECT", "dw-genai-dev"
)  # Replace with actual project ID if not set
DATASET_ID = "revenue_dashboard"
TABLE_ID = "revenue_growth"
NUM_ROWS = 1000


def generate_fake_data(num_rows):
    segments = ["Enterprise", "SMB", "Consumer", "Government", "Education"]
    regions = ["North America", "EMEA", "APAC", "LATAM"]

    data = []
    # Generate data for the last 365 days to ensure it shows up in "Last 1 year" view
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=365)

    for _ in range(num_rows):
        date = start_date + datetime.timedelta(days=random.randint(0, 365))
        segment = random.choice(segments)
        region = random.choice(regions)
        # Base revenue + random variation
        revenue = random.uniform(1000, 50000)
        if segment == "Enterprise":
            revenue *= 5

        # Growth rate (randomized but slightly correlated with revenue for realism)
        growth_rate = random.uniform(-0.1, 0.3)

        data.append(
            {
                "date": date,
                "market_segment": segment,
                "revenue": round(revenue, 2),
                "growth_rate": round(growth_rate, 4),
                "region": region,
            }
        )

    return pd.DataFrame(data)


def setup_bigquery(df):
    client = bigquery.Client(project=PROJECT_ID)

    # Create Dataset
    dataset_ref = client.dataset(DATASET_ID)
    try:
        client.get_dataset(dataset_ref)
        print(f"Dataset {DATASET_ID} already exists.")
    except Exception:
        print(f"Creating dataset {DATASET_ID}...")
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = "US"
        client.create_dataset(dataset)

    # Create Table and Load Data
    table_ref = dataset_ref.table(TABLE_ID)
    job_config = bigquery.LoadJobConfig(
        schema=[
            bigquery.SchemaField("date", "DATE"),
            bigquery.SchemaField("market_segment", "STRING"),
            bigquery.SchemaField("revenue", "FLOAT"),
            bigquery.SchemaField("growth_rate", "FLOAT"),
            bigquery.SchemaField("region", "STRING"),
        ],
        write_disposition="WRITE_TRUNCATE",  # Overwrite if exists
    )

    print(f"Loading {len(df)} rows into {DATASET_ID}.{TABLE_ID}...")
    job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()  # Wait for the job to complete
    print("Data loaded successfully.")


if __name__ == "__main__":
    print("Generating fake data...")
    df = generate_fake_data(NUM_ROWS)
    print(df.head())

    # Check if we are authenticated or just generating data
    try:
        setup_bigquery(df)
    except Exception as e:
        print(f"Failed to upload to BigQuery: {e}")
        print("Please ensure you have Google Cloud credentials set up.")
        print("You can run 'gcloud auth application-default login' to authenticate.")
