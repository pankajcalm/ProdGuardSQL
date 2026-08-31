SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.ReleaseItems WHERE ReleaseItemId = 1001 AND Status = N'STAGED';
