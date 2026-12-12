-- Учебная схема данных процесса «Поставка и обновление программного продукта»
-- (ОКВЭД 58.29)

CREATE TABLE product (
    product_id      serial PRIMARY KEY,
    code            varchar(30) NOT NULL UNIQUE,
    name            varchar(150) NOT NULL,
    current_version varchar(30) NOT NULL,
    product_license varchar(30) NOT NULL
);

CREATE TABLE employee (
    employee_id serial PRIMARY KEY,
    full_name   varchar(150) NOT NULL,
    role        varchar(30) NOT NULL CHECK (role IN ('разработчик', 'релиз-менеджер',
                                                     'специалист ИБ', 'тестировщик'))
);

CREATE TABLE signing_key (
    key_id     varchar(20) PRIMARY KEY,
    owner_id   int NOT NULL REFERENCES employee,
    status     varchar(10) NOT NULL CHECK (status IN ('active', 'revoked')),
    valid_from date NOT NULL,
    valid_to   date NOT NULL
);

CREATE TABLE customer (
    customer_id serial PRIMARY KEY,
    inn         varchar(12) NOT NULL UNIQUE,
    name        varchar(200) NOT NULL
);

CREATE TABLE license (
    license_id    serial PRIMARY KEY,
    customer_id   int NOT NULL REFERENCES customer,
    product_id    int NOT NULL REFERENCES product,
    kind          varchar(20) NOT NULL CHECK (kind IN ('EULA-Standard', 'EULA-Enterprise')),
    valid_from    date NOT NULL,
    support_until date NOT NULL,
    seats         int NOT NULL CHECK (seats > 0),
    UNIQUE (customer_id, product_id)
);

CREATE TABLE request (
    request_id   varchar(10) PRIMARY KEY,
    product_id   int NOT NULL REFERENCES product,
    requested_by int NOT NULL REFERENCES employee,
    depends_on   varchar(10) REFERENCES request,
    version      varchar(30) NOT NULL,
    req_type     varchar(10) NOT NULL CHECK (req_type IN ('release', 'update', 'hotfix', 'security')),
    channel      varchar(10) NOT NULL CHECK (channel IN ('cdn', 'portal')),
    size_mb      numeric(10, 1) NOT NULL CHECK (size_mb > 0),
    audience     int NOT NULL CHECK (audience >= 0),
    tests_status varchar(10) NOT NULL,
    cvss         numeric(3, 1),
    created      date NOT NULL,
    due          date NOT NULL,
    decision     varchar(30) NOT NULL DEFAULT 'на проверке'
);

CREATE TABLE artifact (
    artifact_id serial PRIMARY KEY,
    request_id  varchar(10) NOT NULL REFERENCES request ON DELETE CASCADE,
    key_id      varchar(20) REFERENCES signing_key,
    file_name   varchar(120) NOT NULL,
    sha256      char(64) NOT NULL,
    size_mb     numeric(10, 1) NOT NULL
);

CREATE TABLE check_finding (
    finding_id serial PRIMARY KEY,
    request_id varchar(10) NOT NULL REFERENCES request ON DELETE CASCADE,
    rule_code  char(3) NOT NULL,
    severity   varchar(10) NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    message    text NOT NULL,
    resolved   boolean NOT NULL DEFAULT false
);

CREATE TABLE queue_entry (
    queue_id     serial PRIMARY KEY,
    request_id   varchar(10) NOT NULL UNIQUE REFERENCES request ON DELETE CASCADE,
    position     int NOT NULL CHECK (position > 0),
    priority     numeric(6, 2) NOT NULL,
    planned_date date NOT NULL,
    hold         boolean NOT NULL DEFAULT false
);

CREATE TABLE delivery (
    delivery_id serial PRIMARY KEY,
    artifact_id int NOT NULL REFERENCES artifact,
    customer_id int NOT NULL REFERENCES customer,
    channel     varchar(10) NOT NULL,
    started_at  timestamp NOT NULL,
    finished_at timestamp,
    status      varchar(15) NOT NULL CHECK (status IN ('ok', 'failed', 'hash_mismatch')),
    est_seconds numeric(10, 1) NOT NULL
);
