# windrose-finance

AI + open-source platform. No expensive ERP needed.
AI + 开源平台，再也不需要昂贵的 ERP。

This code was written by Windrose founder Wen Han himself.
本代码由 Windrose 创始人韩文自己编写。

Windrose keeps one ledger in open-source Odoo. The only sources are bank statements, invoices and contracts.
Every entity books once, in its local accounting standard and functional currency. Group consolidation is IFRS: the local books plus adjustments for differences only. IFRS, US GAAP, Belgian GAAP and China GAAP are reporting views of the same lines, not separate sets of books.

Windrose 在开源 Odoo 里只保留一套账。来源只有银行流水、发票和合同。
每个主体按所在地会计准则和记账本位币只记一次。集团合并按 IFRS，即各主体原账加上只记差异的调整。IFRS、美国 GAAP、比利时 GAAP、中国 GAAP 是同一批分录的报告视图，不另做一套账。

## Layout

- `parsers/` — bank statement parsers: camt.053 / MT940 (KBC, Belfius and other EU banks), Bank of China PDF, Zheshang Bank PDF.
- `connectors/` — Ramp, Brex and First Citizens API pulls, normalized to the same row format. Credentials are read from environment variables only.
- `ledger/` — the SQLite ledger schema and rules: sources, one booking per entity, consolidation adjustments, reporting faces.
- `linkedin/` — LinkedIn captions and one-page images in 20 languages. See `linkedin/INDEX.md`.

## Notes

- Account numbers, transaction samples and company data have been removed. Examples use placeholder accounts.
- Amounts are never added across currencies.
- Nothing is posted without approval.

## Formats

Bank statements: camt.053 (ISO 20022 XML), MT940, Excel (xlsx/xls), CSV, PDF, and JSON from the Ramp and Brex APIs. Every parser writes the same row: date, counterparty, description, currency, amount, source file.

## Audit trail

Each bank line keeps its source and source file. Each ledger line records its document kind (bank, invoice, contract or payroll) and its evidence. Reconciliation and statement tie-out tables record whether the books tie or show a gap.

## License

Apache-2.0
