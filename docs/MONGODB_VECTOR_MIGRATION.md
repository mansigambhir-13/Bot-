# MongoDB Vector Storage Migration

## Overview

We have successfully migrated from Qdrant to MongoDB for vector storage in the Mem0 personalization system. This consolidates all data storage into a single MongoDB instance, simplifying the architecture and reducing resource usage.

## What Changed

### Before
- **Regular Data**: MongoDB (user profiles, sessions, clothing data)
- **Vector Data**: Qdrant (embeddings for personalization)
- **Two separate databases** to manage and maintain

### After
- **All Data**: MongoDB (regular data + vector embeddings)
- **Single database** for everything
- **Native MongoDB Atlas Vector Search** capabilities

## Technical Details

### Configuration Update

In `/src/core/mem0_config.py`, the vector store configuration was changed from:

```python
"vector_store": {
    "provider": "qdrant",
    "config": {
        "collection_name": MEM0_COLLECTION_NAME,
        "path": "./qdrant_data",
        "embedding_model_dims": get_embedding_dimensions()
    }
}
```

To:

```python
"vector_store": {
    "provider": "mongodb",
    "config": {
        "db_name": MEM0_DB_NAME,
        "collection_name": MEM0_COLLECTION_NAME + "_vectors",
        "mongo_uri": MONGODB_URI,
        "embedding_model_dims": get_embedding_dimensions()
    }
}
```

### New MongoDB Collections

The migration created two new collections:
- `user_memories_vectors`: Stores the actual memory embeddings
- `mem0migrations`: Tracks Mem0 system migrations

### Mem0 Library Upgrade

Updated from `mem0ai==0.1.29` to `mem0ai==0.1.115` to get MongoDB vector storage support.

## Benefits

1. **Simplified Architecture**: One database instead of two
2. **Reduced Resource Usage**: No need to run Qdrant in memory
3. **Easier Deployment**: One less service to deploy and configure
4. **Unified Backup**: Single backup strategy for all data
5. **Better Integration**: Native MongoDB features for vector search
6. **Cost Efficiency**: No separate vector database infrastructure

## Migration Status

✅ **Completed**:
- Updated Mem0 configuration
- Upgraded Mem0 library
- Created MongoDB vector collections
- Updated .gitignore
- Tested vector storage functionality

⚠️ **Note**: The old Qdrant directories (`qdrant_data/`, `qdrant_storage/`) can be safely removed as they are no longer needed.

## Cleanup Instructions

To remove the old Qdrant data:

```bash
# Remove Qdrant directories
rm -rf qdrant_data/
rm -rf qdrant_storage/
```

## Performance Impact

No negative performance impact expected. MongoDB's native vector search is optimized for production workloads and should provide similar or better performance compared to the local Qdrant instance.

## Troubleshooting

If you encounter issues:

1. Ensure MongoDB connection string is correct in `.env`
2. Verify the MongoDB user has permissions to create collections and indexes
3. Check that `mem0ai>=0.1.115` is installed
4. Review logs for any vector search index creation errors

## References

- [MongoDB Atlas Vector Search Documentation](https://www.mongodb.com/docs/atlas/atlas-vector-search/)
- [Mem0 Documentation - MongoDB Vector Store](https://docs.mem0.ai/integrations/vector-databases/mongodb)