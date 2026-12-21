# Cosmetics Store Telegram Bot

[نسخه فارسی](README_FA.md)

A database-driven cosmetics store implemented as a Telegram bot for a university Database Systems course.

## Project Information

- University: Shahid Beheshti University
- Department: Computer Science
- Course: Database Systems
- Project Type: Academic Project
- Developer: Razia Mohseni
- Year: 2026

## Project Overview

This project implements a cosmetics shopping system integrated with a Telegram bot and a relational PostgreSQL database.

The system supports customer authentication, product browsing, shopping cart management, order placement, simulated payments, address management, order tracking, customer reviews, and product ratings.

The application uses Vercel for cloud deployment and Neon for cloud PostgreSQL hosting.

## Live Demo

- Telegram Bot: [@cosmetics_store_sbu_bot](https://t.me/cosmetics_store_sbu_bot)
- Backend: https://cosmetics-store-bot.vercel.app
- GitHub: https://github.com/RaziaMohseni/cosmetics-store_bot

The cloud deployment allows the bot to operate independently of the developer's local computer, subject to hosting availability and free-tier limits.

## Features

### Customer Accounts

- Customer registration and authentication
- Telegram account linking
- Customer profile management
- Secure password hashing
- Account logout

### Product Catalog

- Browse distinct purchasable products rather than individual seller offers
- Paginated catalog with up to 10 products per page and previous/next navigation
- Selectable search results and filters by category, brand, and skin type
- Product details including brand, category, skin type, description, ratings, and review count
- Seller-specific offers sorted by ascending price
- Compare seller prices, stock quantities, and expiration dates before purchasing
- Select a seller and quantity directly from the product's offers

### Shopping and Orders

- Shopping cart management
- Separate cart entries for the same product purchased from different sellers
- Seller-specific quantity and price calculations
- Shopping cart quantity updates
- Removal of shopping cart items
- Order placement
- Simulated payment processing
- Order status tracking

### Address Management

- Adding customer addresses
- Viewing saved addresses
- Editing customer addresses
- Deleting addresses with confirmation

### Customer Reviews and Ratings

- Rating products from 1 to 5 stars
- Optional written reviews
- Reviews restricted to delivered orders
- Verification of customer order ownership
- Prevention of duplicate reviews for each order item
- Display of average product ratings
- Display of total review counts
- Viewing recent customer reviews
- Support for Persian and English review text
- Review cancellation using /cancel
- Rating submission without text using /skip

### Additional Features

- Persian-language Telegram interface
- Customer support information
- Persistent conversation state using PostgreSQL
- Telegram webhook integration
- Cloud-based application deployment

## Technologies

| Technology | Purpose |
|------------|---------|
| Python | Backend development |
| PostgreSQL | Relational database |
| Neon | Cloud database hosting |
| Vercel | Cloud application deployment |
| Telegram Bot API | User interface |
| pyTelegramBotAPI | Telegram bot development |
| Psycopg | PostgreSQL connectivity |
| Flask | Web authentication and webhook endpoint |
| Flask-WTF | CSRF protection |
| Werkzeug | Password hashing |
| Python-dotenv | Environment variable management |
| Git and GitHub | Version control |

## System Architecture

```mermaid
flowchart TD
    A[Telegram User] --> B[Telegram Bot API]
    B --> C[Telegram Webhook]
    C --> D[Vercel Flask Application]
    A --> E[Web Authentication]
    E --> D
    D --> F[Python Backend]
    F --> G[Neon PostgreSQL]
    G --> H[16 Business Tables]
    G --> I[Conversation State]
```

The production application uses Telegram webhooks rather than continuous polling.

Local development uses Telegram polling and a local Flask authentication server.

Conversation state is stored in PostgreSQL to support multi-step interactions in a serverless environment.

## Database Design

The main business database consists of 16 relational tables in the public schema.

| Table | Description |
|-------|-------------|
| address | Customer addresses |
| brand | Cosmetic brands |
| cart | Customer shopping carts |
| cart_item | Shopping cart items |
| category | Product categories |
| customer | Customer accounts |
| offer | Seller-specific product offers |
| order_item | Order items |
| order_status_history | Order status history |
| orders | Customer orders |
| payment | Payment information |
| product | Cosmetic products |
| product_skin_type | Product and skin type relationships |
| review | Customer reviews and product ratings |
| seller | Seller accounts |
| skin_type | Skin type classifications |

### Database Constraints

- 16 Primary Key constraints
- 16 Foreign Key constraints
- 9 UNIQUE constraints
- CHECK constraints
- Composite primary keys
- Composite foreign keys
- Referential integrity
- Automatically generated identifiers

These counts refer to the 16 main business tables.

### Review Integrity

The review table uses database constraints to ensure data integrity:

- Primary key on review_id
- Foreign key on order_item_id
- UNIQUE constraint on order_item_id
- CHECK constraint restricting ratings to values between 1 and 5
- Optional review text
- Automatically generated review identifiers
- Automatic review creation timestamps

The application also verifies customer ownership and delivered order status before accepting a review.

Average ratings and review counts are calculated dynamically using SQL aggregate functions.

### Runtime Database Schema

The application uses an additional technical schema:

`bot_runtime`

The `bot_runtime.conversation_state` table stores pending conversation steps.

This technical table is separate from the 16 main business tables and supports multi-step Telegram interactions.

## Project Structure

```text
cosmetics-store_bot/
|
|-- app.py
|-- main.py
|-- bot.py
|-- database.py
|-- auth.py
|-- auth_token.py
|-- account_link.py
|-- web_auth.py
|-- address.py
|-- cart.py
|-- orders.py
|-- payment.py
|-- tracking.py
|-- review.py
|-- conversation_state.py
|-- step_backend.py
|-- test_bot.py
|-- test_db.py
|
|-- sql/
|   |-- schema.sql
|   |-- seed_data.sql
|   |-- queries.sql
|   |-- vercel_runtime.sql
|
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- README.md
|-- README_FA.md
```

### Main Application Modules

| File | Responsibility |
|------|----------------|
| app.py | Cloud application and Telegram webhook |
| main.py | Local application entry point |
| bot.py | Telegram interface and message handlers |
| database.py | PostgreSQL connectivity |
| auth.py | Customer authentication |
| auth_token.py | Authentication token management |
| account_link.py | Telegram account linking |
| web_auth.py | Web authentication |
| address.py | Customer address operations |
| cart.py | Product catalog queries, seller offers, and shopping cart operations |
| orders.py | Order creation |
| payment.py | Simulated payments |
| tracking.py | Order tracking |
| review.py | Customer reviews and rating calculations |
| conversation_state.py | Persistent conversation state |
| step_backend.py | PostgreSQL-backed Telegram step handlers |
| test_bot.py | Telegram connectivity testing |
| test_db.py | Database connectivity testing |

## SQL Files

### schema.sql

Creates the main database structure, including 16 business tables, primary keys, foreign keys, unique constraints, and check constraints.

### seed_data.sql

Provides 160 synthetic sample records, with 10 records for each of the 16 business tables.

The script is intended for a newly created, empty database.

Sample customer and seller accounts are not intended for login without configuring valid password hashes.

### queries.sql

Contains 26 sections of representative SQL operations:

- Table and column inspection
- Database constraint inspection
- Product search and filtering
- JOIN operations
- Shopping cart calculations
- Order management queries
- Payment information
- Order status tracking
- Aggregate functions
- Record counting
- INSERT, UPDATE, and DELETE demonstrations

Run these queries using the synthetic test database.

### vercel_runtime.sql

Creates the additional runtime database structures required for persistent conversation state.

## Local Installation

### 1. Clone the repository

```bash
git clone https://github.com/RaziaMohseni/cosmetics-store_bot.git
cd cosmetics-store_bot
```

### 2. Install dependencies

Python 3.12 is recommended.

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file using `.env.example` as a template.

```env
BOT_TOKEN=your_telegram_bot_token
DATABASE_URL=your_postgresql_connection_string
AUTH_SECRET_KEY=your_auth_secret_key
WEB_BASE_URL=http://127.0.0.1:5000
TELEGRAM_WEBHOOK_SECRET=your_webhook_secret
```

Use your own Telegram bot token, database connection string, and securely generated secret keys.

Never commit the `.env` file to GitHub.

### 4. Initialize the database

Create an empty PostgreSQL test database and execute:

```bash
psql -d cosmetics_store_test -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -d cosmetics_store_test -v ON_ERROR_STOP=1 -f sql/seed_data.sql
psql -d cosmetics_store_test -v ON_ERROR_STOP=1 -f sql/vercel_runtime.sql
```

Provide the appropriate PostgreSQL connection parameters for your environment.

### 5. Run the application

```bash
python main.py
```

The local web authentication server uses:

http://127.0.0.1:5000

Use a separate Telegram test bot and test database for local development.

Do not run local polling with the production bot token while its webhook is active.

## Cloud Deployment

The production application is deployed using:

- GitHub for source code management
- Vercel for the Python and Flask backend
- Neon for PostgreSQL database hosting
- Telegram webhooks for receiving updates

### Deployment Configuration

Configure the required environment variables in Vercel.

Set WEB_BASE_URL to the production HTTPS application URL.

Initialize the required database schemas and register the Telegram webhook using the production `/webhook` endpoint and the configured webhook secret.

The `/health` endpoint provides a basic application health check.

Production credentials must remain outside the public repository.

## Testing and Validation

The SQL scripts and new review functionality were tested using a separate PostgreSQL 18 test database.

| Test | Result |
|------|--------|
| Database schema creation | Passed |
| Creation of 16 business tables | Passed |
| Insertion of 160 sample records | Passed |
| SQL query execution | Passed |
| INSERT, UPDATE, DELETE demonstration | Passed |
| Local Telegram bot execution | Passed |
| Local web authentication | Passed |
| Telegram account linking | Passed |
| Customer review submission | Passed |
| Review storage in PostgreSQL | Passed |
| Previously reviewed item exclusion | Passed |
| Average product rating display | Passed |
| Product review count display | Passed |
| Customer review retrieval | Passed |
| Persian review text display in Telegram | Passed |

### Catalog and Multi-seller Shopping Tests

| Test | Environment | Result |
|---|---|---|
| Distinct product catalog | Local and cloud | Passed |
| Next and previous page navigation | Local | Passed |
| Product details and seller display | Local and cloud | Passed |
| Selectable product search results | Local | Passed |
| Category, brand, and skin type filters | Local | Passed |
| Three sellers sorted by price | Local | Passed |
| Same product from two different sellers in cart | Local | Passed |
| Multi-seller cart total (720,000) | Local | Passed |
| Add product to cart and verify seller and total | Cloud | Passed |
| Remove test cart item | Cloud | Passed |

### Cloud Review and Deployment Validation

A simulated paid order was marked delivered for testing. A customer submitted a five-star review, which was verified in PostgreSQL and displayed in Telegram. The reviewed order item was no longer offered for review, and the product rating and review count were updated correctly.

Cloud address creation, viewing, and editing were also tested. The catalog update was published to GitHub and deployed successfully to Vercel (commit `6bb03d3`).

These results describe the tested scenarios, not exhaustive automated test coverage. Multi-seller comparison and pagination navigation were verified locally; the cloud catalog and purchase-to-cart flow were verified separately.

## Security and Privacy

- Password hashing
- Environment-based credential management
- CSRF protection for web authentication
- Telegram webhook secret validation
- Customer order ownership verification
- Parameterized SQL queries in the review module
- Database integrity constraints
- Review input validation
- Synthetic data for demonstration
- Separation of local testing and production environments
- Exclusion of private credentials and database backups from the repository

## Project Limitations

This project was developed for academic and educational purposes.

- Payments are simulated.
- Real payment gateways are not integrated.
- Live customer support is not available.
- Cloud services are subject to free-tier usage limits.
- Continuous production availability is not guaranteed.
- The catalog is limited to products with at least one in-stock, unexpired offer.
- Some demonstration records contain placeholder names or descriptions.
- The checkout button remains visible when the cart is empty; empty-cart checkout behavior was not verified in the final catalog test.
- Test orders and reviews may remain in the demonstration database.

## Author

**Razia Mohseni**

Computer Science Student

Shahid Beheshti University
GitHub: https://github.com/RaziaMohseni


---

Academic Database Systems Project | 2026
## 🎥 Bot Demonstration Video

https://github.com/user-attachments/assets/b465c609-ddef-4b51-b392-6110b955e8bf

[Download the high-quality video](./bot_demo.mp4)
