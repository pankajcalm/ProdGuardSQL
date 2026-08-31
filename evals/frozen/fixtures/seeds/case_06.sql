DELETE FROM dbo.BatchItems;

INSERT INTO dbo.BatchItems (BatchItemId, BatchCode, Status)
VALUES
    (1, N'BATCH-A-001', N'PENDING'),
    (2, N'BATCH-A-002', N'PENDING'),
    (3, N'BATCH-A-003', N'PENDING'),
    (4, N'BATCH-A-004', N'PENDING'),
    (5, N'BATCH-A-005', N'PENDING'),
    (6, N'BATCH-B-001', N'PENDING');
