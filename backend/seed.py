"""
Seeds CockroachDB with realistic demo memories so semantic search looks
impressive out of the box. Run: python seed.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.agent.orchestrator import remember
from app.config import DEFAULT_PROJECT_ID

SEED_MEMORIES = [
    dict(
        type="BUG", title="Slow Users API — missing index on user_id",
        description="The GET /users/:id endpoint was taking 3.2s under load. Root cause was a full table scan on the users table because queries filtering by user_id had no supporting index.",
        solution="Added a secondary index: CREATE INDEX idx_users_user_id ON users(user_id);",
        outcome="Response time dropped from ~3.2s to ~40ms.",
    ),
    dict(
        type="INCIDENT", title="Database connection pool exhaustion during traffic spike",
        description="During a marketing campaign traffic spike, the API started returning 500 errors. The connection pool (max 10 connections) was exhausted because long-running analytics queries were holding connections.",
        solution="Increased pool size to 50, added a separate read-replica pool for analytics queries, and added a query timeout of 5s.",
        outcome="No further pool-exhaustion incidents; p99 latency stayed under 300ms during the next spike.",
    ),
    dict(
        type="BUG", title="Authentication tokens silently expiring mid-session",
        description="Users were being logged out unexpectedly. JWT tokens had a 15-minute expiry with no refresh mechanism, and the frontend wasn't handling 401s gracefully.",
        solution="Implemented refresh-token rotation with a 7-day sliding expiry and added an axios interceptor to silently refresh on 401.",
        outcome="Session-related support tickets dropped by ~90%.",
    ),
    dict(
        type="LESSON", title="Failed caching approach: in-memory cache without invalidation",
        description="We added an in-process in-memory cache for product data to reduce DB load, but it caused stale-data bugs across multiple app instances because there was no invalidation strategy.",
        solution="Reverted the in-memory cache; replaced with Redis with explicit TTLs and pub/sub-based invalidation on writes.",
        outcome="Stale-data bugs eliminated; cache hit rate ~85%.",
    ),
    dict(
        type="DECISION", title="Adopted Redis for session storage and caching",
        description="We evaluated in-memory caching, Memcached, and Redis for session storage and hot-path caching. Needed pub/sub, persistence options, and data structures beyond simple key-value.",
        solution="Chose Redis (managed, e.g. ElastiCache) for its data structures, pub/sub, and wide ecosystem support.",
        outcome="Session lookups went from ~25ms (DB) to ~1ms (Redis); enabled real-time cache invalidation.",
    ),
    dict(
        type="INCIDENT", title="Database migration caused downtime on orders table",
        description="A schema migration adding a NOT NULL column to the large `orders` table locked the table and caused ~4 minutes of downtime during a business-hours deploy.",
        solution="Adopted an expand-contract migration pattern: add nullable column, backfill in batches, then add NOT NULL constraint in a separate deploy.",
        outcome="Subsequent migrations to the same table caused zero downtime.",
    ),
    dict(
        type="INCIDENT", title="Deployment failure due to missing environment variable",
        description="A production deploy crash-looped because a new required environment variable (STRIPE_WEBHOOK_SECRET) wasn't set in the prod environment, only in staging.",
        solution="Added a startup config-validation check that fails fast with a clear error, and added required env vars to the deployment checklist / CI secrets audit.",
        outcome="No repeat incidents of this class since the check was added.",
    ),
    dict(
        type="BUG", title="API timeouts calling third-party shipping provider",
        description="Checkout requests were timing out intermittently because the shipping-rate third-party API had no client-side timeout, so slow upstream responses blocked the request thread.",
        solution="Added a 3s client timeout with exponential backoff retry (max 2 retries) and a circuit breaker that falls back to a cached flat-rate estimate.",
        outcome="Checkout timeout errors dropped from ~2% to <0.1% of requests.",
    ),
    dict(
        type="ARCHITECTURE", title="Moved from monolith to modular services for billing",
        description="The billing logic was tightly coupled inside the monolith, making it hard to test and causing unrelated deploys to risk billing regressions.",
        solution="Extracted billing into a separate service with its own datastore, communicating via an internal REST API and event queue for async updates.",
        outcome="Billing-related deploy incidents dropped to near zero; billing team can now ship independently.",
    ),
    dict(
        type="SOLUTION", title="Reduced API latency with database query optimization",
        description="The /dashboard endpoint aggregated data with several sequential N+1 queries, causing 1.5-2s load times.",
        solution="Rewrote the aggregation using a single query with JOINs and window functions instead of N+1 application-level loops; added covering indexes for the join columns.",
        outcome="Dashboard load time dropped from ~1.8s to ~150ms.",
    ),
    dict(
        type="LESSON", title="Connection pool sizing must account for serverless concurrency",
        description="After moving part of the API to a serverless deployment, database connections spiked far beyond the configured pool size because each serverless instance opened its own pool.",
        solution="Introduced PgBouncer (transaction pooling mode) in front of CockroachDB to centralize connection pooling across serverless instances.",
        outcome="Eliminated 'too many connections' errors under burst traffic.",
    ),
    dict(
        type="DECISION", title="Chose CockroachDB for horizontally scalable relational storage",
        description="Needed a relational database that could scale horizontally across regions with strong consistency, without the operational overhead of manual sharding.",
        solution="Migrated primary datastore to CockroachDB Cloud, leveraging its distributed SQL engine and native vector support for the memory/embedding use case.",
        outcome="Simplified multi-region deployment and unlocked native vector search for the AI memory layer without a separate vector database.",
    ),
]


def main():
    print(f"Seeding {len(SEED_MEMORIES)} memories into project {DEFAULT_PROJECT_ID}...")
    for i, m in enumerate(SEED_MEMORIES, 1):
        remember(
            type_=m["type"],
            title=m["title"],
            description=m["description"],
            solution=m.get("solution"),
            outcome=m.get("outcome"),
            project_id=DEFAULT_PROJECT_ID,
        )
        print(f"  [{i}/{len(SEED_MEMORIES)}] stored: {m['title']}")
    print("Done. Embeddings were generated via Amazon Bedrock and stored in CockroachDB.")


if __name__ == "__main__":
    main()
