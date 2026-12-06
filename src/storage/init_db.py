#!/usr/bin/env python3
"""Mục đích: Tạo các collection MongoDB kèm validator và index theo thiết kế dữ liệu (docs/0-chung/thiet-ke-du-lieu.md, docs/6-luu-tru/dac-ta.md) và contract aspect-mention v3; cập nhật lần cuối: 2026-12-06.

Tác giả bản đầu: Việt (Công việc 3, 28/10). Bản 26/11 đổi sang bộ nhãn chốt (src/labeling/final_labels.py) và thêm
collection `analysis_results` (kết quả Q1–Q5 của Công việc 12, dashboard đọc). Bản 06/12 thêm `explore_results`
(kết quả khai thác thêm, dashboard đọc). 9 collection: models, videos, comments, aspect_mentions, aggregates (chỉ lưu
số đếm, không lưu %), alerts, gold_labels, analysis_results, explore_results. Nạp dữ liệu thật: src/storage/load_db.py.
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict

# Add project root to sys.path to support direct script execution
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pymongo
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

from src.labeling.final_labels import ATTITUDES, DIM2_LABELS, MODEL_MENTION, PURPOSES

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("init_db")

# 9 Collection Names
COLLECTIONS = [
    "models",
    "videos",
    "comments",
    "aspect_mentions",
    "aggregates",
    "alerts",
    "gold_labels",
    "analysis_results",
    "explore_results",
]

# Nhãn theo contract aspect-mention v3, lấy từ bộ nhãn chốt (không chép tay)
CANONICAL_ASPECTS = list(DIM2_LABELS)
SENTIMENTS = list(ATTITUDES)
LABEL_SOURCES = ["rule", "llm", "model", "human"]
MENTION_SCHEMA_VERSION = 3
COMPARE_WINNERS = ["target", "other", "tie"]

# JSON Schema Validators for MongoDB
SCHEMA_VALIDATORS: Dict[str, Dict[str, Any]] = {
    "models": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["model_id", "title", "brand", "launch_date", "rivals"],
            "properties": {
                "model_id": {"bsonType": "string"},
                "title": {"bsonType": "string"},
                "brand": {"bsonType": "string"},
                "segment": {"bsonType": "string"},
                "launch_date": {"bsonType": "string"},
                "predecessor_id": {"bsonType": ["string", "null"]},
                "rivals": {"bsonType": "array"},
                "aliases": {"bsonType": "array"},
            },
        }
    },
    "videos": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["video_id", "title", "published_at"],
            "properties": {
                "video_id": {"bsonType": "string"},
                "video_model": {"bsonType": "string"},
                "channel_id": {"bsonType": "string"},
                "channel_name": {"bsonType": "string"},
                "title": {"bsonType": "string"},
                "published_at": {"bsonType": "string"},
            },
        }
    },
    "comments": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "comment_id",
                "video_id",
                "model",
                "text",
                "published_at",
            ],
            "properties": {
                "comment_id": {"bsonType": "string"},
                "video_id": {"bsonType": "string"},
                "model": {"bsonType": "string"},
                "text": {"bsonType": "string"},
                "text_clean": {"bsonType": "string"},
                "text_norm": {"bsonType": "string"},
                "text_hash": {"bsonType": ["string", "null"]},
                "author_hash": {"bsonType": ["string", "null"]},
                "author_channel_created_at": {"bsonType": ["string", "null"]},
                "like_count": {"bsonType": "int"},
                "is_spam": {"bsonType": "bool"},
                "is_minigame": {"bsonType": "bool"},
                "is_vietnamese": {"bsonType": "bool"},
                "q6_flags": {"bsonType": ["array", "null"], "items": {"bsonType": "string"}},
                "is_suspected_coordinated": {"bsonType": "bool"},
                "published_at": {"bsonType": "string"},
            },
        }
    },
    "aspect_mentions": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "mention_id",
                "comment_id",
                "clause_idx",
                "clause_text",
                "source",
                "video_id",
                "video_model",
                "target_model",
                "aspect",
                "sentiment",
                "published_at",
                "label_source",
                "model_version",
                "schema_version",
            ],
            "properties": {
                "mention_id": {"bsonType": "string"},
                "comment_id": {"bsonType": "string"},
                "clause_idx": {"bsonType": "int"},
                "clause_text": {"bsonType": "string"},
                "source": {"bsonType": "string"},
                "video_id": {"bsonType": "string"},
                "video_model": {"bsonType": "string"},
                "target_model": {"bsonType": ["string", "null"]},
                "author_hash": {"bsonType": ["string", "null"]},
                "author_is_creator": {"bsonType": "bool"},
                "parent_id": {"bsonType": ["string", "null"]},
                "aspect": {"bsonType": "string", "enum": CANONICAL_ASPECTS},
                "sentiment": {"bsonType": "string", "enum": SENTIMENTS},
                "confidence": {"bsonType": ["double", "null"]},
                "is_owner": {"bsonType": ["bool", "null"]},
                "purposes": {"bsonType": ["array", "null"], "items": {"enum": list(PURPOSES)}},
                "model_mention": {"enum": [None] + list(MODEL_MENTION)},
                "target_model_source": {"bsonType": ["string", "null"]},
                "defect_type": {"bsonType": "null"},
                "compare_with": {"bsonType": ["string", "null"]},
                "compare_winner": {"bsonType": ["string", "null"]},
                "published_at": {"bsonType": "string"},
                "days_since_launch": {"bsonType": ["int", "null"]},
                "label_source": {"bsonType": "string", "enum": LABEL_SOURCES},
                "model_version": {"bsonType": "string"},
                "schema_version": {"enum": [MENTION_SCHEMA_VERSION]},
            },
        }
    },
    "aggregates": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "agg_id",
                "target_model",
                "aspect",
                "week_since_launch",
                "video_id",
                "source",
                "model_version",
                "n_pos",
                "n_neg",
                "n_neu",
            ],
            "properties": {
                "agg_id": {"bsonType": "string"},
                "target_model": {"bsonType": "string"},
                "aspect": {"bsonType": "string"},
                "week_since_launch": {"bsonType": "int"},
                "video_id": {"bsonType": "string"},
                "source": {"bsonType": "string"},
                "model_version": {"bsonType": "string"},
                "n_pos": {"bsonType": "int"},
                "n_neg": {"bsonType": "int"},
                "n_neu": {"bsonType": "int"},
                "n_cmp": {"bsonType": "int"},
                "n_total": {"bsonType": "int"},
                "n_opinionated": {"bsonType": "int"},
                "updated_at": {"bsonType": "string"},
            },
        }
    },
    "alerts": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["alert_id", "target_model", "aspect", "metric", "severity", "created_at"],
            "properties": {
                "alert_id": {"bsonType": "string"},
                "target_model": {"bsonType": "string"},
                "aspect": {"bsonType": "string"},
                "metric": {"bsonType": "string"},
                "severity": {"bsonType": "string", "enum": ["info", "warning", "critical"]},
                "created_at": {"bsonType": "string"},
            },
        }
    },
    "gold_labels": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["clause_id", "comment_id", "clause_text", "annotator", "label_source", "split"],
            "properties": {
                "clause_id": {"bsonType": "string"},
                "comment_id": {"bsonType": "string"},
                "clause_text": {"bsonType": "string"},
                "annotator": {"bsonType": "string"},
                "label_source": {"bsonType": "string", "enum": ["human", "llm"]},
                "split": {"bsonType": "string", "enum": ["train", "test"]},
            },
        }
    },
    "analysis_results": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["analysis_id", "target_model", "model_version", "result"],
            "properties": {
                "analysis_id": {"bsonType": "string"},
                "target_model": {"bsonType": "string"},
                "model_version": {"bsonType": "string"},
                "result": {"bsonType": "object"},
            },
        }
    },
    # Kết quả khai thác thêm (docs/6-luu-tru/dac-ta.md mục 4.9); load_db.py kiểm thêm phần riêng tư trước khi ghi
    "explore_results": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["explore_id", "explore_version", "model_version", "source_sha256", "result"],
            "properties": {
                "explore_id": {"bsonType": "string"},
                "explore_version": {"bsonType": "string"},
                "model_version": {"bsonType": "string"},
                "source_sha256": {"bsonType": "string"},
                "result": {"bsonType": "object"},
            },
        }
    },
}


def get_db_client(uri: str, mock: bool = False):
    """
    Connect to MongoDB. If mock=True or connection fails with fallback,
    returns a mongomock client.
    """
    if mock:
        import mongomock

        logger.info("Initializing mongomock client (offline / simulation mode).")
        return mongomock.MongoClient()

    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        logger.info("Successfully connected to live MongoDB at %s", uri)
        return client
    except ConnectionFailure as e:
        logger.warning("Could not connect to live MongoDB at %s: %s", uri, e)
        logger.warning("Falling back to mongomock client for offline execution.")
        import mongomock

        return mongomock.MongoClient()


def init_database(client, db_name: str = "smartphone_analytics", drop: bool = False):
    """
    Initializes collections, schema validators, and indexes.
    """
    db = client[db_name]
    logger.info("Initializing database: '%s'", db_name)

    existing_collections = db.list_collection_names()

    for col_name in COLLECTIONS:
        if drop and col_name in existing_collections:
            logger.info("Dropping existing collection: '%s'", col_name)
            db[col_name].drop()

        if col_name not in db.list_collection_names():
            validator = SCHEMA_VALIDATORS.get(col_name)
            try:
                if validator and hasattr(db, "create_collection"):
                    db.create_collection(col_name, validator=validator)
                    logger.info("Created collection '%s' with schema validator.", col_name)
                else:
                    db.create_collection(col_name)
                    logger.info("Created collection '%s'.", col_name)
            except Exception as e:
                logger.debug("create_collection notice for %s: %s", col_name, e)
                _ = db[col_name]

    # Build Indexes
    create_indexes(db)
    logger.info("All %d collections initialized successfully with proper indexes.", len(COLLECTIONS))
    return db


def create_indexes(db):
    """
    Sets up primary unique indexes and query-optimizing compound indexes.
    """
    logger.info("Creating indexes across all %d collections...", len(COLLECTIONS))

    # 1. models
    db.models.create_index([("model_id", pymongo.ASCENDING)], unique=True, name="idx_models_pk")
    db.models.create_index([("brand", pymongo.ASCENDING)], name="idx_models_brand")

    # 2. videos
    db.videos.create_index([("video_id", pymongo.ASCENDING)], unique=True, name="idx_videos_pk")
    db.videos.create_index(
        [("video_model", pymongo.ASCENDING), ("published_at", pymongo.DESCENDING)],
        name="idx_videos_model_pub",
    )

    # 3. comments (bao gồm index phục vụ Q6: trùng text, burst 5 phút, cross-video, lọc minigame)
    db.comments.create_index([("comment_id", pymongo.ASCENDING)], unique=True, name="idx_comments_pk")
    db.comments.create_index(
        [("model", pymongo.ASCENDING), ("published_at", pymongo.ASCENDING)],
        name="idx_comments_model_pub",
    )
    db.comments.create_index([("video_id", pymongo.ASCENDING)], name="idx_comments_video")
    db.comments.create_index(
        [("video_id", pymongo.ASCENDING), ("published_at", pymongo.ASCENDING)],
        name="idx_comments_video_pub",
    )
    db.comments.create_index(
        [("text_hash", pymongo.ASCENDING), ("author_hash", pymongo.ASCENDING)],
        name="idx_comments_q6_text_author",
    )
    db.comments.create_index(
        [("author_hash", pymongo.ASCENDING), ("published_at", pymongo.ASCENDING)],
        name="idx_comments_q6_author_pub",
    )
    db.comments.create_index(
        [("is_minigame", pymongo.ASCENDING), ("is_spam", pymongo.ASCENDING)],
        name="idx_comments_minigame_spam",
    )

    # 4. aspect_mentions (Key for Q1 - Q6; ưu tiên model_version đứng đầu theo ESR rule)
    db.aspect_mentions.create_index(
        [("mention_id", pymongo.ASCENDING)], unique=True, name="idx_aspect_mentions_pk"
    )
    db.aspect_mentions.create_index(
        [
            ("model_version", pymongo.ASCENDING),
            ("target_model", pymongo.ASCENDING),
            ("aspect", pymongo.ASCENDING),
            ("days_since_launch", pymongo.ASCENDING),
        ],
        name="idx_mentions_ver_model_aspect_days",
    )
    db.aspect_mentions.create_index(
        [
            ("model_version", pymongo.ASCENDING),
            ("target_model", pymongo.ASCENDING),
            ("is_owner", pymongo.ASCENDING),
            ("sentiment", pymongo.ASCENDING),
            ("days_since_launch", pymongo.ASCENDING),
        ],
        name="idx_mentions_q5_owner_sentiment",
    )
    db.aspect_mentions.create_index(
        [
            ("model_version", pymongo.ASCENDING),
            ("compare_with", pymongo.ASCENDING),
            ("target_model", pymongo.ASCENDING),
        ],
        name="idx_mentions_q3b_compare",
    )
    db.aspect_mentions.create_index(
        [
            ("model_version", pymongo.ASCENDING),
            ("author_hash", pymongo.ASCENDING),
            ("published_at", pymongo.ASCENDING),
        ],
        name="idx_mentions_q6_author",
    )
    db.aspect_mentions.create_index([("comment_id", pymongo.ASCENDING)], name="idx_mentions_comment")

    # 5. aggregates (Counts only: n_pos, n_neg, n_neu, n_cmp; NO % field)
    db.aggregates.create_index(
        [("agg_id", pymongo.ASCENDING)], unique=True, name="idx_aggregates_pk"
    )
    db.aggregates.create_index(
        [
            ("model_version", pymongo.ASCENDING),
            ("target_model", pymongo.ASCENDING),
            ("week_since_launch", pymongo.ASCENDING),
            ("aspect", pymongo.ASCENDING),
        ],
        name="idx_aggregates_ver_rollup",
    )

    # 6. alerts
    db.alerts.create_index([("alert_id", pymongo.ASCENDING)], unique=True, name="idx_alerts_pk")
    db.alerts.create_index(
        [
            ("target_model", pymongo.ASCENDING),
            ("severity", pymongo.ASCENDING),
            ("created_at", pymongo.DESCENDING),
        ],
        name="idx_alerts_model_severity_time",
    )

    # 7. gold_labels
    db.gold_labels.create_index(
        [("clause_id", pymongo.ASCENDING), ("annotator", pymongo.ASCENDING)],
        unique=True,
        name="idx_gold_labels_pk",
    )
    db.gold_labels.create_index(
        [("split", pymongo.ASCENDING), ("aspects.aspect", pymongo.ASCENDING)],
        name="idx_gold_split_aspect",
    )

    # 8. analysis_results (Q1–Q5 của Công việc 12, mỗi máy X × phiên bản nhãn một document)
    db.analysis_results.create_index([("analysis_id", pymongo.ASCENDING)], unique=True, name="idx_analysis_results_pk")

    # 9. explore_results (kết quả khai thác thêm, mỗi phiên bản phép đo × phiên bản nhãn một document)
    db.explore_results.create_index([("explore_id", pymongo.ASCENDING)], unique=True, name="idx_explore_results_pk")


def main():
    parser = argparse.ArgumentParser(description="Initialize MongoDB schema for smartphone sentiment analytics.")
    parser.add_argument(
        "--uri",
        default=os.getenv("MONGO_URI", "mongodb://localhost:27017"),
        help="MongoDB connection URI (default: mongodb://localhost:27017)",
    )
    parser.add_argument(
        "--db",
        default=os.getenv("MONGO_DB", "smartphone_analytics"),
        help="Database name (default: smartphone_analytics)",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Force using in-memory mongomock (useful for offline tests)",
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop existing collections before creating new ones",
    )

    args = parser.parse_args()

    client = get_db_client(args.uri, mock=args.mock)
    db = init_database(client, db_name=args.db, drop=args.drop)

    cols = db.list_collection_names()
    logger.info("Initialization complete! Collections present: %s", cols)


if __name__ == "__main__":
    main()
