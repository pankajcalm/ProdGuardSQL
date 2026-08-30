UPDATE dbo.FeatureFlags
SET IsEnabled = 1
WHERE FeatureKey = N'AdaptiveRouting';
