# Adagio Visitor IDs Updater

A Google Cloud Function that runs daily to update Firestore database with user-visitor ID pairs retrieved from BigQuery.

## Quick Start

1. **Clone and configure**:
   ```bash
   git clone https://github.com/your-username/adagio-visitor-ids-updater.git
   cd adagio-visitor-ids-updater
   ```

2. **Update configuration**:
   - Edit `main.py` and replace the BigQuery query with your actual data source
   - Update `deploy.sh` with your project details

3. **Deploy**:
   ```bash
   ./deploy.sh
   ```

## Features

- ✅ Daily automated execution via Cloud Scheduler
- ✅ BigQuery integration for data retrieval
- ✅ Firestore batch updates for efficiency
- ✅ Comprehensive logging and error handling
- ✅ Easy deployment with automated scripts
- ✅ Production-ready configuration

## Documentation

See [README.md](README.md) for detailed setup and configuration instructions.

## License

MIT License - see LICENSE file for details.
