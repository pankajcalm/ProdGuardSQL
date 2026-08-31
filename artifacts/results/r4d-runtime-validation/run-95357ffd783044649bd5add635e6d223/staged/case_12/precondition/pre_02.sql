SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.AppConfig WHERE Environment <> 'PROD';
