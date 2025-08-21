# Archived Scripts

This directory contains completed migration and setup scripts that are no longer needed for day-to-day operations.

## Migration Scripts (Completed)
- `migrate_to_s3.py` - Initial migration from local storage to S3
- `migrate_to_public_bucket.py` - Migration to public S3 buckets  
- `migrate_clothes_to_public.py` - Specific clothing image migration
- `upload_local_to_public_bucket.py` - Local image upload utility
- `update_mongodb_urls.py` - Updated MongoDB URLs to use S3

## Setup Scripts (Completed)
- `setup_s3_buckets.py` - Automated S3 bucket creation and configuration
- `setup_e2e_storage.py` - E2E Networks storage setup
- `fix_e2e_public_access.py` - E2E public access configuration

## Diagnostic Scripts (No Longer Needed)
- `diagnose_bucket_access.py` - S3 bucket access troubleshooting
- `test_s3_public_access.py` - S3 public access testing

## Notes
- All migrations have been completed successfully
- E2E Networks buckets are manually configured with public access
- These scripts are kept for reference but should not be needed again
- You can safely delete this entire directory if you want to clean up further

## Current Setup
- **User Images**: Stored in E2E bucket with phone-specific naming
- **Clothing Catalog**: Public E2E bucket at `https://objectstore.e2enetworks.net/cloths-data/`
- **Try-on Results**: Stored in E2E with public access