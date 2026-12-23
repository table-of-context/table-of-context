# User overview pagination

The administrator user overview (`#users`) now requests one page from `GET /admin/users` instead of downloading the workforce and filtering/slicing it in the browser. The existing table, pagination controls, disabled-user highlighting, editor and deletion dialog remain in use.

## API contract

`GET /admin/users` requires an enabled administrator session and returns:

```json
{
  "items": [],
  "total": 0,
  "catalogue_total": 0,
  "offset": 0,
  "limit": 25
}
```

- `offset`: nonnegative, default 0.
- `limit`: 1–100, default 25. The overview always requests 25.
- `search`: at most 255 characters, matched as literal text against usernames, names, emails, platform roles/labels and assigned or owned domain names.
- `role`: optional `guest` or `admin`.
- `domain_id`: optional positive domain ID; includes functional owners and domain responsibility holders.

Filters apply before pagination. People with multiple responsibilities appear once. Disabled accounts remain visible. `total` counts matching people and `catalogue_total` counts everyone in the directory.

Changing the search returns you to page one. If you delete the last record on a page, the directory returns to the preceding page.

## Scope and capacity

Use `GET /users/search` to find up to 20 enabled people when assigning ownership. Use `GET /users/identities?ids=...` to display up to 100 people by ID, including existing owners whose accounts have been disabled.
