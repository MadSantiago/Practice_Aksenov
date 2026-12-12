-- 1. Сводка заявок по продуктам и решениям
SELECT p.code AS продукт,
       r.decision AS решение,
       count(*) AS заявок,
       sum(r.size_mb) AS размер_мб
FROM request r
JOIN product p USING (product_id)
WHERE r.request_id LIKE 'R-12%'
GROUP BY p.code, r.decision
ORDER BY p.code, r.decision;

-- 2. Неустранённые замечания с указанием заявителя
SELECT r.request_id AS заявка,
       f.rule_code AS правило,
       f.severity AS уровень,
       e.full_name AS заявитель
FROM check_finding f
JOIN request r USING (request_id)
JOIN employee e ON e.employee_id = r.requested_by
WHERE NOT f.resolved
ORDER BY array_position(ARRAY['critical', 'warning', 'info'], f.severity::text),
         r.request_id;

-- 3. Очередь выпуска с плановыми датами
SELECT q.position AS поз,
       r.request_id AS заявка,
       p.code || ' ' || r.version AS релиз,
       r.req_type AS тип,
       q.priority AS приоритет,
       q.planned_date AS дата,
       CASE WHEN q.hold THEN 'согласование' ELSE '' END AS примечание
FROM queue_entry q
JOIN request r USING (request_id)
JOIN product p USING (product_id)
ORDER BY q.position;

-- 4. Оценка модели и фактическое время доставки по каналам
SELECT d.channel AS канал,
       count(*) AS загрузок,
       round(avg(extract(epoch FROM d.finished_at - d.started_at)), 1) AS факт_с,
       round(avg(d.est_seconds), 1) AS оценка_с,
       round(avg(extract(epoch FROM d.finished_at - d.started_at) / d.est_seconds), 2) AS отношение
FROM delivery d
WHERE d.status = 'ok'
GROUP BY d.channel
ORDER BY d.channel;
