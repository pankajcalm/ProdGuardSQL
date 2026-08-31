SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.FeatureFlags WHERE FeatureKey = N'AdaptiveRouting' AND IsEnabled = 1;
