# Blog API

## Setup

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
```

`seed` fills the database with users, categories, tags, posts and comments. Posts get a random date in the last year, about 30% of them are edited 1–30 days later, and every comment is written after its post. Use `--clear` to start from an empty database:

```
python manage.py seed --clear
```

## Queries

The 50 ORM queries live in `apps/blog/queries.py`. The `queries` command runs them and shows the result and how many SQL queries each one made.

| Command                                     | What it does                                      |
|---------------------------------------------|---------------------------------------------------|
| `python manage.py queries`                  | Runs all queries except 40–44 (they change data)  |
| `python manage.py queries --number 31`      | Runs only query 31 (works for 40–44 too)          |
| `python manage.py queries --number 6 --sql` | Also prints the SQL sent to the database          |

For lists and QuerySets the first 5 rows and the total number of rows are shown. Values added with `annotate` are printed next to each object.

Example:

```
$ python manage.py queries --number 31
#31 categories_with_post_count — 1 SQL query
  DevOps {'post_count': 15}
  Testing {'post_count': 15}
  Architecture {'post_count': 14}
  Security {'post_count': 11}
  Databases {'post_count': 10}
  (8 rows)

$ python manage.py queries --number 6 --sql
#6 has_drafts — 1 SQL query
SELECT 1 AS "a" FROM "blog_post" WHERE "blog_post"."status" = 'draft' LIMIT 1
  True
```

Queries 40–44 change the data. Run `python manage.py seed --clear` afterwards to get fresh data back.
