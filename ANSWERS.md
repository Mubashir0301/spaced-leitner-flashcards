# Technical Assessment Answers

### 1. Scaling the Leitner Queue to Millions of Flashcards

To query due flashcards efficiently when the database grows to millions of rows, the current sequential table scan will quickly degrade. The primary bottleneck is the filter condition `next_review <= now` combined with the sort order `box ASC, id ASC`.

In a production environment (like PostgreSQL), we would optimize this with a composite B-tree index tailored to our query pattern:
```sql
CREATE INDEX idx_flashcards_review_queue ON flashcards (next_review, box, id);
```

This composite index allows the query planner to perform an index range scan directly on the `next_review` timestamp, and then retrieve pre-sorted results by `box` and `id` without resorting to an expensive filesort operation in memory. 

Additionally, we can implement table partitioning based on ranges of `next_review` (e.g., partitioning by month or week) so that the database engine only scans active partitions containing due cards, leaving historical or far-future review cards untouched.

---

### 2. Database Session Lifecycles and Thread Safety

In this implementation, database sessions are managed using the FastAPI Dependency Injection system through the `get_db` generator function:
```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

This represents the **Session-per-Request** pattern. When a web request is received, FastAPI calls `get_db()`, instantiating a new SQLAlchemy session. This session is bound to the thread handling that specific request (or the asynchronous execution context). 
- **Thread Safety**: Because each request thread obtains its own isolated session instance from `SessionLocal()`, sessions are never shared concurrently between different worker threads.
- **Connection Leak Prevention**: The `try...finally` block guarantees that `db.close()` is executed immediately after the request finishes and a response is returned, returning the connection back to the database connection pool regardless of whether the transaction succeeded or threw an error.
- **SQLite Concurrency**: By using SQLite in write-ahead logging (WAL) mode and ensuring `check_same_thread=False` is set only for thread routing, we prevent thread-related database crashes, though for production we would swap SQLite for PostgreSQL to support true concurrent connection pooling (using PgBouncer).

---

### 3. Multi-Tenant Architecture and Database Schema Modifications

To transition this standalone app into a secure multi-tenant system with user registration and isolated decks, we must introduce the following changes:

#### Schema Additions
1. **`users` Table**:
   - `id`: UUID (Primary Key)
   - `email`: String (Unique, Indexed)
   - `password_hash`: String
   - `created_at`: DateTime
2. **`flashcards` Table Update**:
   - Add `user_id` as a foreign key referencing `users(id)`:
     ```python
     user_id = Column(UUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
     ```

#### Code Modifications
- **Shared-Database Shared-Schema Isolation**: We enforce tenant separation at the query level. Every single read, write, update, or delete operation must filter by the authenticated user's ID:
  ```python
  db.query(models.Flashcard).filter(
      models.Flashcard.user_id == current_user.id,
      models.Flashcard.next_review <= now
  )
  ```
- **Global Query Filters**: In SQLAlchemy, we can implement a custom query class or compiler that automatically appends `where(user_id = current_user_id)` to every statement to prevent developer errors from accidentally leaking data across tenants.
- **Migration Strategy**: Use `Alembic` to auto-generate migration files that add the new table, inject the nullable/non-nullable constraints, and backfill any pre-existing rows with a default system tenant.

---

### 4. Global Timezones, Scheduled Reviews, and Clock Skew

Handling Leitner spaced reviews globally across multiple timezones requires strict standards to prevent review queues from jumping or stalling.

#### Best Practices
1. **Database UTC Storage**: Store all timestamps in the database strictly in UTC without timezone offsets (`TIMESTAMP WITHOUT TIME ZONE` mapped to Python's UTC-naive datetimes).
2. **Dynamic UI Rendering**: The server responds with UTC-formatted dates. In a full client-server model, the client browser parses the UTC datetime string and renders it in the user's localized timezone using standard web APIs (e.g., `Intl.DateTimeFormat`).
3. **Queue Sorting is Clock-Agnostic**: Since both the scheduler (`now = utcnow()`) and the stored database timestamps are UTC, the queue order remains fully consistent regardless of where the user is physically located.
4. **Mitigating Server-Client Clock Skew**:
   - If a client relies on client-side timestamps to send check-ins, we ignore client clocks entirely. The server calculates all interval jumps (`datetime.utcnow() + interval`) using the database/application server clock.
   - Run Network Time Protocol (NTP) daemons (like `chrony` or `systemd-timesyncd`) on our production cloud servers to keep server clocks synchronized to within milliseconds of global reference clocks.

---

### 5. Production Security Vulnerabilities and Mitigations

Our lightweight, native stack has several security vectors that must be hardened before deploying to a production network:

#### 1. Cross-Site Request Forgery (CSRF)
- **Vulnerability**: Since the frontend uses standard HTML forms with POST methods and cookie-based sessions, it is highly susceptible to CSRF attacks where an external malicious site tricks a user's browser into deleting cards or submitting fake reviews.
- **Mitigation**: Implement `asgi-csrf` middleware or a custom FastAPI dependency that generates cryptographically secure CSRF tokens, embeds them as hidden inputs in all Jinja templates (e.g., `<input type="hidden" name="csrf_token" value="{{ token }}">`), and validates them on all state-changing endpoints (POST/PUT/DELETE).

#### 2. SQL Injection (SQLi)
- **Vulnerability**: If raw SQL queries are written using string formatting, attackers could input malicious strings into card questions or answers to execute arbitrary database code.
- **Mitigation**: This app is protected by SQLAlchemy's Object Relational Mapper (ORM), which automatically parameters-binds all queries under the hood. To maintain this, we must strictly forbid raw string interpolation inside `db.execute()`.

#### 3. Cross-Site Scripting (XSS)
- **Vulnerability**: If a user submits a flashcard with standard HTML or `<script>` tags, rendering it dynamically in the template could execute malicious JavaScript in the viewer's browser.
- **Mitigation**: Jinja2 automatically escapes HTML outputs by default (e.g. `{{ card.question }}`). We must avoid using the `|safe` filter or any custom unescaped output methods.

#### 4. Lack of Rate Limiting
- **Vulnerability**: Scripted clients could spam the `/cards` endpoint to bloat the SQLite database, causing a Denial of Service (DoS) through disk-space exhaustion.
- **Mitigation**: Set up middleware rate limiting using `slowapi` in Python, or configure rate limits at the reverse proxy layer (e.g., Nginx or Cloudflare) to block IP addresses submitting more than 10 requests per second.
