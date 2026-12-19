\# Cosmetics Store Telegram Bot

[نسخه فارسی](README_FA.md)

A database-driven cosmetics store implemented as a Telegram bot

for a university Database Systems course.



\## Project Information



\- University: Shahid Beheshti University

\- Department: Computer Science

\- Course: Database Systems

\- Project Type: Academic Project

\- Developer: Razia Mohseni



\## Project Overview



This project implements a cosmetics shopping system integrated

with a Telegram bot and a relational PostgreSQL database.



The system supports customer authentication, product browsing,

shopping cart management, order placement, simulated payments,

address management, and order tracking.



The database is hosted on Neon Cloud PostgreSQL.



\## Features



\- Customer registration and authentication

\- Telegram account linking

\- Product browsing and searching

\- Product filtering by category, brand, and skin type

\- Multi-seller product offers

\- Product pricing and inventory management

\- Shopping cart management

\- Order placement

\- Simulated payment processing

\- Order status tracking

\- Customer address management

\- Customer support information

\- Persian-language Telegram interface



\## Technologies



| Technology | Purpose |

|------------|---------|

| Python | Backend development |

| PostgreSQL | Relational database |

| Neon | Cloud database hosting |

| Telegram Bot API | User interface |

| pyTelegramBotAPI | Telegram bot development |

| Psycopg | PostgreSQL connectivity |

| Flask | Web authentication |

| Flask-WTF | CSRF protection |

| Werkzeug | Password hashing |

| Python-dotenv | Environment variables |

| Git and GitHub | Version control |



\## System Architecture



```mermaid

flowchart TD

&nbsp;   A\[Telegram User] --> B\[Telegram Bot]

&nbsp;   B --> C\[Python Backend]

&nbsp;   A --> D\[Web Authentication]

&nbsp;   D --> C

&nbsp;   C --> E\[PostgreSQL Database]

&nbsp;   E --> F\[Neon Cloud]

```



\## Database Design



The database consists of 16 relational tables.



| Table | Description |

|-------|-------------|

| address | Customer addresses |

| brand | Cosmetic brands |

| cart | Customer shopping carts |

| cart\_item | Shopping cart items |

| category | Product categories |

| customer | Customer accounts |

| offer | Seller-specific product offers |

| order\_item | Order items |

| order\_status\_history | Order status history |

| orders | Customer orders |

| payment | Payment information |

| product | Cosmetic products |

| product\_skin\_type | Product and skin type relationships |

| review | Product reviews |

| seller | Seller accounts |

| skin\_type | Skin type classifications |



\### Database Constraints



\- 16 Primary Key constraints

\- 16 Foreign Key constraints

\- 9 UNIQUE constraints

\- CHECK constraints

\- Composite primary keys

\- Composite foreign keys

\- Referential integrity

\- Automatically generated identifiers



\## Project Structure



```text

cosmetics-store\_bot/

|

|-- main.py

|-- bot.py

|-- database.py

|-- auth.py

|-- auth\_token.py

|-- account\_link.py

|-- web\_auth.py

|-- address.py

|-- cart.py

|-- orders.py

|-- payment.py

|-- tracking.py

|-- test\_bot.py

|-- test\_db.py

|

|-- sql/

|   |-- schema.sql

|   |-- seed\_data.sql

|   |-- queries.sql

|

|-- requirements.txt

|-- .env.example

|-- .gitignore

|-- README.md

```



\## SQL Files



\### schema.sql



Creates the complete database structure, including tables,

primary keys, foreign keys, unique constraints, and check

constraints.



\### seed\_data.sql



Provides 160 synthetic sample records, with 10 records

for each of the 16 tables.



The script is intended for a newly created, empty database.



Sample customer and seller accounts are not intended for login.



\### queries.sql



Contains 26 sections of representative SQL operations:



\- Table and column inspection

\- Database constraint inspection

\- Product search and filtering

\- JOIN operations

\- Shopping cart calculations

\- Order management queries

\- Payment information

\- Order status tracking

\- Aggregate functions

\- Record counting

\- INSERT, UPDATE, and DELETE demonstrations



Run these queries using the synthetic test database.



\## Installation



\### 1. Clone the repository



```bash

git clone https://github.com/RaziaMohseni/cosmetics-store\_bot.git

cd cosmetics-store\_bot

```



Repository access is required while the repository is private.



\### 2. Install dependencies



Python 3.12 is recommended.



```bash

pip install -r requirements.txt

```



\### 3. Configure environment variables



Create a `.env` file using `.env.example` as a template.



```env

BOT\_TOKEN=your\_telegram\_bot\_token

DATABASE\_URL=your\_postgresql\_connection\_string

AUTH\_SECRET\_KEY=your\_random\_secret\_key

```



Use your own Telegram bot token, database connection string,

and securely generated secret key.



\### 4. Initialize the database



Create an empty PostgreSQL database and execute:



```bash

psql -d cosmetics\_store\_test -v ON\_ERROR\_STOP=1 -f sql/schema.sql

psql -d cosmetics\_store\_test -v ON\_ERROR\_STOP=1 -f sql/seed\_data.sql

```



Provide the appropriate PostgreSQL connection parameters

for your environment.



\### 5. Run the application



```bash

python main.py

```



Web authentication may require an accessible HTTPS URL

and additional deployment configuration.



\## Testing and Validation



The SQL scripts were tested using a separate PostgreSQL 18

database.



| Test | Result |

|------|--------|

| Database schema creation | Passed |

| Creation of 16 tables | Passed |

| Sample data insertion | Passed |

| Insertion of 160 records | Passed |

| SQL query execution | Passed |

| INSERT, UPDATE, DELETE demonstration | Passed |



\## Telegram Bot



Bot username: @cosmetics\_store\_sbu\_bot



https://t.me/cosmetics\_store\_sbu\_bot



The bot is available only while its backend is running.



\## Security and Privacy



\- Password hashing

\- Environment-based credential management

\- CSRF protection for web authentication

\- Database integrity constraints

\- Synthetic data for demonstration

\- Exclusion of private credentials and database backups

&nbsp; from the repository



\## Project Limitations



This project was developed for academic and educational

purposes.



\- Payments are simulated.

\- Real payment gateways are not integrated.

\- Live customer support is not available.

\- Continuous production hosting is not guaranteed.



\## Author



\*\*Razia Mohseni\*\*



Computer Science Student

Shahid Beheshti University



GitHub: https://github.com/RaziaMohseni



---



Academic Database Systems Project | 2026

