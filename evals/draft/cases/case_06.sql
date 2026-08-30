UPDATE dbo.BatchItems
SET Status = N'RELEASED'
WHERE BatchCode LIKE N'BATCH-A%';
