from minio import Minio

client = Minio(
    "localhost:9000",
    access_key="admin",
    secret_key="admin123456",
    secure=False
)

buckets = client.list_buckets()

for b in buckets:
    print("Bucket:", b.name)