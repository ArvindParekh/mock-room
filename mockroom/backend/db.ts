// The round's database: SQLite in memory, through Node's built-in node:sqlite. Every time your server starts, it
// starts again from seed.sql (users, products, applications). The API is synchronous, like better-sqlite3:
//   db.prepare("SELECT * FROM users WHERE id = ?").get(id)   one row, or undefined
//   db.prepare("SELECT ... LIMIT ? OFFSET ?").all(10, 20)    every row
//   db.prepare("INSERT INTO ... VALUES (?, ?)").run(a, b)    { changes, lastInsertRowid }
//   db.exec("CREATE TABLE ...")                              any SQL, no rows back
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";

export const db = new DatabaseSync(":memory:");
db.exec("PRAGMA foreign_keys = ON");
db.exec(readFileSync(new URL("./seed.sql", import.meta.url), "utf8"));
