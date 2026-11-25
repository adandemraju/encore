# Encore

CS 4750 Concert Tracking Database Project

## Prerequisites

- VS Code
- Git
- Access to the Encore GitHub repository
- Access to the Encore GCP project

## 1. Clone the Repository

Accept the GitHub invitation and clone the Encore repository into VS Code.

## 2. Install VS Code Extensions

- SQLTools
- SQLTools MySQL/MariaDB/TiDB Driver

## 3. Install Google Cloud Tools (Mac)

Using Homebrew, run:

```bash
brew install cloud-sql-proxy
brew install --cask gcloud-cli
```

## 4. Authenticate with Google Cloud

```bash
gcloud auth application-default login
```

Sign in using the Google account associated with the Encore GCP project.

## 5. Start the Cloud SQL Auth Proxy

```bash
cloud-sql-proxy encore-512220:us-east4:encore-4750
```

Keep this terminal running while working with the database.

## 6. Configure SQLTools

| Field | Value |
|---|---|
| Connection name | Encore |
| Driver | MySQL |
| Server | 127.0.0.1 |
| Port | 3306 |
| Database | encore |
| Username | root |
| Password mode | SQLTools Driver Credentials |
| Password | Obtain privately from the team |
| SSL | Disabled (proxy handles encryption) |

Test the connection, save it, and connect.

## 7. Test the Database

Open database/queries.sql and click Run on active connection.

```sql
SELECT * FROM artist;
```

## Important Notes

- Restart the Cloud SQL Auth Proxy whenever you begin a new database session and it is not already running.
- Never commit passwords or Google Cloud credentials.
- Everyone is connected to the same live database.
- Be careful when running UPDATE, DELETE, DROP, or ALTER statements.
- Pull the latest changes before starting work.
- Use feature branches and pull requests when developing new features.

