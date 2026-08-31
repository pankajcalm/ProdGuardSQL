DELETE FROM dbo.WorkQueue;

INSERT INTO dbo.WorkQueue (WorkItemId, QueueGroup, Status)
VALUES
    (201, N'nightly', N'READY'),
    (202, N'nightly', N'READY'),
    (203, N'daily', N'READY'),
    (204, N'daily', N'READY');
