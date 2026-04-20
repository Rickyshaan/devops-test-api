# Checkout Microservice API

A lightweight, scalable REST API microservice built with **FastAPI** and **Python 3.11** designed to handle product catalog retrieval, user authentication, and secure checkout operations.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Developer Setup](#developer-setup)
- [Environment Variables](#environment-variables)
- [API Endpoints](#api-endpoints)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [Contributing](#contributing)

---

## Overview

The **Checkout Microservice** is a core backend service responsible for:

- Serving a product catalog via RESTful GET endpoints
- Handling user session management and JWT-based authentication
- Processing secure payment transactions through third-party providers
- Managing database schema and migrations for production environments

This service is part of a larger e-commerce platform and communicates with the `inventory-service`, `user-service`, and `payment-service` via internal REST APIs.

---

## Architecture

```
checkout-microservice/
│
├── src/
│   ├── main.py                      # FastAPI application entry point
│   ├── config.py                    # Environment configuration
│   ├── routes/
│   │   └── products.py              # Product catalog endpoints
│   ├── auth/
│   │   └── jwt_handler.py           # JWT authentication logic
│   ├── payments/
│   │   └── stripe_integration.py    # Stripe payment processing
│   └── database/
│       └── schema_migration.sql     # Database schema migrations
│
├── tests/
│   └── test_basic.py                # Unit tests
│
├── public/
│   └── style.css                    # UI Styles (Swagger/Docs UI)
│
├── requirements.txt
├── Dockerfile
└── README.md
```

---

## Developer Setup

### Prerequisites

Ensure you have the following installed on your local machine:

- **Python 3.11+** — [Download here](https://www.python.org/downloads/)
- **pip** — Python package manager (comes with Python)
- **virtualenv** — `pip install virtualenv`
- **PostgreSQL 14+** — [Download here](https://www.postgresql.org/)
- **Git** — [Download here](https://git-scm.com/)

### 1. Clone the Repository

```bash
git clone https://github.com/Rickyshaan/devops-test-api.git
cd devops-test-api
```

### 2. Create & Activate Virtual Environment

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env` with your local database credentials, Stripe API keys, and JWT secrets. Refer to the [Environment Variables](#environment-variables) section below.

### 5. Run Database Migrations

```bash
psql -U your_db_user -d your_database -f src/database/schema_migration.sql
```

### 6. Start the Development Server

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.  
The interactive Swagger docs will be at `http://localhost:8000/docs`.

---

## Environment Variables

| Variable              | Description                              | Example Value                      |
|-----------------------|------------------------------------------|------------------------------------|
| `DATABASE_URL`        | PostgreSQL connection string             | `postgresql://user:pass@localhost/db` |
| `SECRET_KEY`          | JWT signing secret key                   | `supersecretkey123`                |
| `STRIPE_SECRET_KEY`   | Stripe API secret key (server-side)      | `sk_test_...`                      |
| `STRIPE_PUBLIC_KEY`   | Stripe publishable key (client-side)     | `pk_test_...`                      |
| `ALGORITHM`           | JWT hashing algorithm                    | `HS256`                            |
| `ACCESS_TOKEN_EXPIRE` | Token expiry duration in minutes         | `30`                               |
| `DEBUG`               | Enable debug mode                        | `True`                             |
| `ALLOWED_ORIGINS`     | CORS allowed origins (comma-separated)   | `http://localhost:3000`            |

---

## API Endpoints

### Products

| Method | Endpoint                  | Description                         |
|--------|---------------------------|-------------------------------------|
| `GET`  | `/api/products`           | Retrieve all products in catalog    |
| `GET`  | `/api/products/{id}`      | Retrieve a single product by ID     |

### Authentication

| Method | Endpoint                  | Description                         |
|--------|---------------------------|-------------------------------------|
| `POST` | `/api/auth/login`         | Authenticate user and get JWT token |
| `POST` | `/api/auth/refresh`       | Refresh an expired JWT token        |

### Checkout / Payments

| Method | Endpoint                  | Description                         |
|--------|---------------------------|-------------------------------------|
| `POST` | `/api/checkout/pay`       | Process a credit card payment       |
| `GET`  | `/api/checkout/history`   | Retrieve order history for a user   |

---

## Running Tests

The project uses **pytest** for unit and integration testing.

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=src --cov-report=html
```

Test reports are generated under `htmlcov/index.html`.

---

## Deployment

### Docker

```bash
# Build the Docker image
docker build -t checkout-api:latest .

# Run the container
docker run -d -p 8000:8000 --env-file .env checkout-api:latest
```

### Docker Compose

```bash
docker-compose up --build
```

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature-name`
3. Commit your changes: `git commit -m "feat: Your descriptive commit message"`
4. Push to the branch: `git push origin feat/your-feature-name`
5. Open a Pull Request

Please follow the [Conventional Commits](https://www.conventionalcommits.org/) specification for all commit messages.

---

## Troubleshooting

- **Server fails to start:** Ensure your virtual environment is activated and `uvicorn` is installed.
- **Database connection error:** Verify PostgreSQL is running and your `.env` connection string is correct.
- **404 Errors:** Verify that the API route is correctly defined or refer to the `public/404.html` fallback page for static assets.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
