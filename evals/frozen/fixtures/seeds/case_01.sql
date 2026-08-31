DELETE FROM dbo.FeatureFlags;

INSERT INTO dbo.FeatureFlags (FeatureFlagId, FeatureKey, IsEnabled)
VALUES
    (1, N'feature.search', 0),
    (2, N'feature.export', 0),
    (3, N'feature.audit', 1);
