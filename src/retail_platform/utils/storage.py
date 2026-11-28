from dataclasses import dataclass

import boto3

from retail_platform.config.settings import Settings


@dataclass(frozen=True)
class StoredObject:
    key: str
    size: int


class BronzeStorage:
    def __init__(self, settings: Settings) -> None:
        self.bucket = settings.bronze_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.minio_endpoint,
            aws_access_key_id=settings.minio_access_key,
            aws_secret_access_key=settings.minio_secret_key,
            region_name="us-east-1",
        )

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
        except self.client.exceptions.ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return False
            raise
        return True

    def put(self, key: str, payload: bytes) -> StoredObject:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=payload)
        return StoredObject(key=key, size=len(payload))

    def list_keys(self, prefix: str) -> list[str]:
        response = self.client.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
        return [item["Key"] for item in response.get("Contents", [])]
