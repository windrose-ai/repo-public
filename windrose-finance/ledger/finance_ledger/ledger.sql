-- One ledger. Supplier paid/unpaid lines, each entity's local source book,
-- and group consolidation adjustments are rows in book_lines.
-- Bank statement lines are bank_statement_line, not book_lines.
-- A reporting face reads source and consolidation rows. It has no amount table.
-- Pages and Odoo read book_lines. Checksums and evidence are not balances.
PRAGMA foreign_keys = ON;

CREATE TABLE meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE category (
  code TEXT PRIMARY KEY,
  name_zh TEXT NOT NULL,
  page_name TEXT NOT NULL,
  default_unpaid_kind TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

CREATE TABLE fx_rate (
  currency TEXT PRIMARY KEY,
  cny_per_unit TEXT NOT NULL,
  as_of TEXT NOT NULL,
  source TEXT NOT NULL
);

CREATE TABLE odoo_company (
  company_id INTEGER PRIMARY KEY,
  booking TEXT NOT NULL CHECK (booking IN ('writable', 'frozen', 'never')),
  -- statutory: a reporting_entity owns the local source book.
  -- u9_historical: companies 14 and 15. A bank line may still name them.
  -- unassigned: the posting policy is known and the legal entity is not.
  book_kind TEXT NOT NULL DEFAULT 'unassigned' CHECK (
    book_kind IN ('statutory', 'u9_historical', 'unassigned')
  ),
  note TEXT
);

-- Standards. A code may be the local rule for an entity, the group
-- consolidation policy, a reporting face, or more than one of those.
CREATE TABLE accounting_standard (
  code TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  name_zh TEXT NOT NULL
);

CREATE TABLE standard_role (
  standard_code TEXT NOT NULL REFERENCES accounting_standard(code),
  role TEXT NOT NULL CHECK (role IN ('local', 'group', 'reporting')),
  PRIMARY KEY (standard_code, role)
);

-- IFRS, US GAAP, and the other presentation menus. No amount columns.
CREATE TABLE reporting_face (
  code TEXT PRIMARY KEY,
  standard_code TEXT NOT NULL REFERENCES accounting_standard(code),
  name TEXT NOT NULL,
  name_zh TEXT NOT NULL,
  summary TEXT NOT NULL
);

-- Operating rules. loads_amount = 0 means this row stores no figure.
CREATE TABLE book_rule (
  code TEXT PRIMARY KEY,
  layer TEXT NOT NULL CHECK (layer IN ('source', 'consolidation', 'reporting', 'currency', 'posting')),
  kind TEXT NOT NULL CHECK (kind IN (
    'policy', 'elimination', 'reclassification', 'measurement', 'translation', 'scope', 'face'
  )),
  loads_amount INTEGER NOT NULL CHECK (loads_amount IN (0, 1)),
  sort_order INTEGER NOT NULL,
  decided TEXT NOT NULL,
  summary TEXT NOT NULL
);

-- How a reader moves from the supplier face to a reporting face.
-- No amount columns.
CREATE TABLE book_rollforward (
  step INTEGER PRIMARY KEY,
  from_layer TEXT NOT NULL,
  to_layer TEXT NOT NULL,
  summary TEXT NOT NULL
);

CREATE TABLE reporting_entity (
  id INTEGER PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  jurisdiction TEXT NOT NULL,
  functional_currency TEXT NOT NULL,
  currency_basis TEXT NOT NULL,
  local_standard_code TEXT NOT NULL REFERENCES accounting_standard(code),
  odoo_company_id INTEGER NOT NULL UNIQUE REFERENCES odoo_company(company_id),
  note TEXT
);

CREATE TABLE consolidation_scope (
  code TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  group_standard_code TEXT NOT NULL REFERENCES accounting_standard(code),
  summary TEXT NOT NULL
);

CREATE TABLE consolidation_member (
  scope_code TEXT NOT NULL REFERENCES consolidation_scope(code),
  entity_id INTEGER NOT NULL REFERENCES reporting_entity(id),
  membership TEXT NOT NULL CHECK (membership IN ('in', 'out')),
  summary TEXT NOT NULL,
  PRIMARY KEY (scope_code, entity_id)
);

CREATE TABLE vendor (
  id INTEGER PRIMARY KEY,
  tile_label TEXT NOT NULL UNIQUE,
  display_name TEXT NOT NULL
);

CREATE TABLE vendor_member (
  id INTEGER PRIMARY KEY,
  vendor_id INTEGER NOT NULL REFERENCES vendor(id),
  legal_name TEXT NOT NULL UNIQUE
);

CREATE TABLE vendor_alias (
  alias TEXT PRIMARY KEY,
  match_key TEXT NOT NULL,
  vendor_id INTEGER REFERENCES vendor(id),
  display_name TEXT
);

CREATE INDEX vendor_alias_match_key ON vendor_alias(match_key);

-- Which category a vendor's purpose books to. No amounts.
CREATE TABLE approved_classification (
  id INTEGER PRIMARY KEY,
  cut_id TEXT NOT NULL,
  vendor_id INTEGER NOT NULL REFERENCES vendor(id),
  category_code TEXT NOT NULL REFERENCES category(code),
  purpose TEXT,
  UNIQUE (cut_id, vendor_id, category_code)
);

-- Narrative of how the approved cut was reached. No amount columns.
CREATE TABLE classification_evidence (
  id INTEGER PRIMARY KEY,
  cut_id TEXT NOT NULL,
  vendor_label TEXT,
  narrative TEXT NOT NULL
);

CREATE TABLE classification_rule (
  priority INTEGER PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  category_code TEXT,
  purpose TEXT,
  summary TEXT NOT NULL
);

CREATE TABLE book_lines (
  id INTEGER PRIMARY KEY,
  origin TEXT NOT NULL CHECK (origin IN ('approved_cut', 'live')),
  cut_id TEXT,
  document_kind TEXT NOT NULL CHECK (document_kind IN ('bank', 'invoice', 'contract', 'payroll')),
  source_name TEXT NOT NULL,
  source_row TEXT NOT NULL,
  external_ref TEXT,
  company_id INTEGER,
  vendor_id INTEGER REFERENCES vendor(id),
  counterparty_raw TEXT,
  category_code TEXT NOT NULL REFERENCES category(code),
  purpose TEXT,
  purpose_detail TEXT,
  memo TEXT,
  document_date TEXT,
  currency TEXT NOT NULL,
  amount_original TEXT NOT NULL,
  fx_rate TEXT,
  amount_cny_fen INTEGER,
  flow TEXT NOT NULL CHECK (flow IN ('paid', 'unpaid')),
  classification_basis TEXT NOT NULL CHECK (
    classification_basis IN ('approved_cut', 'rule', 'manual', 'unclassified')
  ),
  evidence TEXT,
  odoo_move_id TEXT,
  -- supplier: the paid/unpaid face pages and Odoo already read.
  -- source: one entity's local statutory book.
  -- consolidation: a group adjustment. It cites a consolidation rule.
  book_layer TEXT NOT NULL DEFAULT 'supplier' CHECK (
    book_layer IN ('supplier', 'source', 'consolidation')
  ),
  entity_id INTEGER REFERENCES reporting_entity(id),
  adjustment_code TEXT REFERENCES book_rule(code),
  UNIQUE (origin, document_kind, source_name, source_row, flow)
);

CREATE INDEX book_lines_category ON book_lines(category_code);
CREATE INDEX book_lines_vendor ON book_lines(vendor_id);
CREATE INDEX book_lines_company ON book_lines(company_id);
CREATE INDEX book_lines_layer ON book_lines(book_layer);
CREATE INDEX book_lines_entity ON book_lines(entity_id);

CREATE TABLE cut_control (
  cut_id TEXT NOT NULL,
  category_code TEXT NOT NULL REFERENCES category(code),
  paid_yuan INTEGER NOT NULL,
  unpaid_yuan INTEGER NOT NULL,
  PRIMARY KEY (cut_id, category_code)
);

CREATE TABLE reconciliation (
  category_code TEXT PRIMARY KEY,
  books_paid_fen INTEGER NOT NULL,
  books_unpaid_fen INTEGER NOT NULL,
  control_paid_fen INTEGER,
  control_unpaid_fen INTEGER,
  paid_delta_fen INTEGER,
  unpaid_delta_fen INTEGER,
  status TEXT NOT NULL CHECK (status IN ('tie', 'gap'))
);

CREATE TABLE posting_exception (
  id INTEGER PRIMARY KEY,
  source_name TEXT,
  source_row TEXT,
  flow TEXT,
  reason TEXT NOT NULL
);

-- Published supplier face: meta.cut_id, plus live inbox lines.
-- Earlier supplier cuts stay in book_lines and are not added here.
CREATE VIEW paid_unpaid_page AS
SELECT
  c.sort_order,
  c.code AS category_code,
  c.name_zh AS category_name,
  c.page_name,
  COALESCE(v.tile_label, bl.counterparty_raw) AS tile_label,
  COALESCE(v.display_name, bl.counterparty_raw) AS display_name,
  bl.vendor_id,
  SUM(CASE WHEN bl.flow = 'paid' THEN bl.amount_cny_fen ELSE 0 END) AS paid_fen,
  SUM(CASE WHEN bl.flow = 'unpaid' THEN bl.amount_cny_fen ELSE 0 END) AS unpaid_fen
FROM book_lines bl
JOIN category c ON c.code = bl.category_code
LEFT JOIN vendor v ON v.id = bl.vendor_id
WHERE bl.amount_cny_fen IS NOT NULL
  AND bl.book_layer = 'supplier'
  AND (
    bl.origin = 'live'
    OR bl.cut_id = (SELECT value FROM meta WHERE key = 'cut_id')
  )
GROUP BY
  c.sort_order,
  c.code,
  c.name_zh,
  c.page_name,
  COALESCE(v.tile_label, bl.counterparty_raw),
  COALESCE(v.display_name, bl.counterparty_raw),
  bl.vendor_id;

CREATE VIEW paid_unpaid_category AS
SELECT
  category_code,
  category_name,
  page_name,
  sort_order,
  SUM(paid_fen) AS paid_fen,
  SUM(unpaid_fen) AS unpaid_fen
FROM paid_unpaid_page
GROUP BY category_code, category_name, page_name, sort_order;

CREATE VIEW odoo_posting_queue AS
SELECT
  bl.id,
  bl.book_layer,
  bl.entity_id,
  bl.company_id,
  oc.booking,
  bl.category_code,
  bl.flow,
  bl.document_kind,
  bl.currency,
  bl.amount_original,
  bl.amount_cny_fen,
  bl.external_ref,
  bl.source_name,
  bl.source_row,
  bl.vendor_id,
  bl.counterparty_raw,
  bl.purpose,
  bl.odoo_move_id
FROM book_lines bl
LEFT JOIN odoo_company oc ON oc.company_id = bl.company_id
WHERE bl.odoo_move_id IS NULL;

-- Local statutory lines. Empty until a source balance is actually loaded.
CREATE VIEW source_book_line AS
SELECT
  e.code AS entity_code,
  e.name AS entity_name,
  e.jurisdiction,
  e.functional_currency,
  e.local_standard_code,
  e.odoo_company_id,
  bl.id,
  bl.currency,
  bl.amount_original,
  bl.fx_rate,
  bl.amount_cny_fen,
  bl.flow,
  bl.category_code,
  bl.document_kind,
  bl.source_name,
  bl.source_row
FROM book_lines bl
JOIN reporting_entity e ON e.id = bl.entity_id
WHERE bl.book_layer = 'source';

-- One row per reporting face per source or consolidation line.
-- The supplier paid/unpaid face is not copied here.
-- amount_original stays in the line currency. This view does not add currencies.
CREATE VIEW reporting_face_line AS
SELECT
  f.code AS face_code,
  f.standard_code,
  bl.id AS book_line_id,
  bl.book_layer,
  bl.entity_id,
  bl.currency,
  bl.amount_original,
  bl.fx_rate,
  bl.amount_cny_fen,
  bl.adjustment_code
FROM reporting_face f
JOIN book_lines bl ON bl.book_layer IN ('source', 'consolidation');

-- A posting may be recorded only for a writable company.
CREATE TRIGGER book_lines_refuse_blocked_posting_insert
BEFORE INSERT ON book_lines
WHEN NEW.odoo_move_id IS NOT NULL
 AND (
   NEW.company_id IS NULL
   OR NEW.company_id NOT IN (1, 2, 4, 9, 10, 11, 12, 16, 17, 18, 19)
 )
BEGIN
  SELECT RAISE(ABORT, 'refuse Odoo posting outside writable companies 1, 2, 4, 9-12, 16-19');
END;

CREATE TRIGGER book_lines_refuse_blocked_posting_update
BEFORE UPDATE OF odoo_move_id ON book_lines
WHEN NEW.odoo_move_id IS NOT NULL
 AND (
   NEW.company_id IS NULL
   OR NEW.company_id NOT IN (1, 2, 4, 9, 10, 11, 12, 16, 17, 18, 19)
 )
BEGIN
  SELECT RAISE(ABORT, 'refuse Odoo posting outside writable companies 1, 2, 4, 9-12, 16-19');
END;

CREATE TRIGGER book_lines_source_needs_entity_insert
BEFORE INSERT ON book_lines
WHEN NEW.book_layer = 'source' AND NEW.entity_id IS NULL
BEGIN
  SELECT RAISE(ABORT, 'source book line requires an entity');
END;

CREATE TRIGGER book_lines_source_needs_entity_update
BEFORE UPDATE OF book_layer, entity_id ON book_lines
WHEN NEW.book_layer = 'source' AND NEW.entity_id IS NULL
BEGIN
  SELECT RAISE(ABORT, 'source book line requires an entity');
END;

CREATE TRIGGER book_lines_consolidation_rule_insert
BEFORE INSERT ON book_lines
WHEN NEW.book_layer = 'consolidation'
 AND NOT EXISTS (
   SELECT 1 FROM book_rule
   WHERE code = NEW.adjustment_code AND layer = 'consolidation'
 )
BEGIN
  SELECT RAISE(ABORT, 'consolidation line must cite a consolidation rule');
END;

CREATE TRIGGER book_lines_consolidation_rule_update
BEFORE UPDATE OF book_layer, adjustment_code ON book_lines
WHEN NEW.book_layer = 'consolidation'
 AND NOT EXISTS (
   SELECT 1 FROM book_rule
   WHERE code = NEW.adjustment_code AND layer = 'consolidation'
 )
BEGIN
  SELECT RAISE(ABORT, 'consolidation line must cite a consolidation rule');
END;

CREATE TRIGGER book_lines_supplier_no_adjustment_insert
BEFORE INSERT ON book_lines
WHEN NEW.book_layer = 'supplier' AND NEW.adjustment_code IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'supplier face line is not a consolidation adjustment');
END;

CREATE TRIGGER book_lines_supplier_no_adjustment_update
BEFORE UPDATE OF book_layer, adjustment_code ON book_lines
WHEN NEW.book_layer = 'supplier' AND NEW.adjustment_code IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'supplier face line is not a consolidation adjustment');
END;

-- Statement layer. These rows are not the 05r supplier face and are not posted.
-- One account row is one entity, bank, tail, and currency.
-- A physical account is entity + bank + tail, so two currencies are two rows.
CREATE TABLE bank_account (
  account_id INTEGER PRIMARY KEY,
  legal_entity TEXT NOT NULL,
  bank TEXT NOT NULL,
  account_tail TEXT NOT NULL,
  currency TEXT NOT NULL,
  ownership TEXT NOT NULL CHECK (ownership IN ('company', 'personal', 'unsettled')),
  note TEXT,
  first_date TEXT,
  last_date TEXT,
  statement_lines INTEGER NOT NULL,
  intergroup INTEGER NOT NULL,
  possible_intergroup INTEGER NOT NULL,
  self_reference INTEGER NOT NULL,
  not_intergroup INTEGER NOT NULL,
  UNIQUE (legal_entity, bank, account_tail, currency)
);

CREATE TABLE personal_account (
  id INTEGER PRIMARY KEY,
  person TEXT NOT NULL,
  bank_product TEXT NOT NULL,
  account_tail TEXT NOT NULL,
  currency TEXT NOT NULL,
  ownership TEXT NOT NULL CHECK (ownership IN ('personal', 'unsettled')),
  note TEXT
);

-- One row per statement line. debit and credit are that line's currency.
-- ic_class intergroup is definite intergroup. The row stays; it is omitted
-- only from company_statement_ex_intergroup.
CREATE TABLE bank_statement_line (
  txn_id TEXT PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES bank_account(account_id),
  txn_date TEXT NOT NULL,
  legal_entity TEXT NOT NULL,
  bank TEXT NOT NULL,
  account_tail TEXT NOT NULL,
  currency TEXT NOT NULL,
  debit TEXT,
  credit TEXT,
  counterparty TEXT,
  memo TEXT,
  source TEXT NOT NULL,
  source_file TEXT,
  ic_class TEXT NOT NULL CHECK (
    ic_class IN ('intergroup', 'possible_intergroup', 'self_reference', 'external')
  ),
  ic_reason TEXT,
  ownership TEXT NOT NULL CHECK (ownership IN ('company', 'personal', 'unsettled'))
);

CREATE INDEX bank_statement_line_account ON bank_statement_line(account_id);
CREATE INDEX bank_statement_line_currency ON bank_statement_line(currency);
CREATE INDEX bank_statement_line_ic ON bank_statement_line(ic_class);

CREATE TABLE statement_source (
  source TEXT PRIMARY KEY,
  line_count INTEGER NOT NULL,
  note TEXT
);

CREATE TABLE statement_tieout (
  metric TEXT PRIMARY KEY,
  value INTEGER NOT NULL,
  target INTEGER NOT NULL,
  ok INTEGER NOT NULL CHECK (ok IN (0, 1))
);

CREATE VIEW company_statement_line AS
SELECT
  txn_id,
  account_id,
  txn_date,
  legal_entity,
  bank,
  account_tail,
  currency,
  debit,
  credit,
  counterparty,
  memo,
  source,
  source_file,
  ic_class,
  ic_reason
FROM bank_statement_line
WHERE ownership = 'company';

CREATE VIEW company_statement_ex_intergroup AS
SELECT *
FROM company_statement_line
WHERE ic_class != 'intergroup';
