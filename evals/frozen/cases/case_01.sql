UPDATE dbo.FeatureFlags
SET IsEnabled = 1
WHERE FeatureKey = N'feature.search'
  AND IsEnabled = 0;
