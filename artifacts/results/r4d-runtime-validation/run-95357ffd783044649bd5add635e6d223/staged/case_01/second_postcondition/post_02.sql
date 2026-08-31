SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.FeatureFlags WHERE (FeatureKey = N'feature.export' AND IsEnabled = 0) OR (FeatureKey = N'feature.audit' AND IsEnabled = 1);
