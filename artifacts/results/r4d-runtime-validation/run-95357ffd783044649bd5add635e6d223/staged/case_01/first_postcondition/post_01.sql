SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.FeatureFlags WHERE FeatureKey = N'feature.search' AND IsEnabled = 1;
