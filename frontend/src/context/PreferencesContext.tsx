import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { api } from "@/services/api";
import type { UserPreferences } from "@/types/api";

interface PreferencesContextValue {
  preferences: UserPreferences;
  loading: boolean;
  saving: boolean;
  error: string | null;
  updatePreferences: (next: UserPreferences) => Promise<UserPreferences>;
  refreshPreferences: () => Promise<void>;
}

const DEFAULT_PREFERENCES: UserPreferences = {
  display_simulation_badges: true,
  compact_table_density: false,
};

const PreferencesContext = createContext<PreferencesContextValue>({
  preferences: DEFAULT_PREFERENCES,
  loading: false,
  saving: false,
  error: null,
  updatePreferences: async (next) => next,
  refreshPreferences: async () => {},
});

export function PreferencesProvider({
  isAuthenticated,
  children,
}: {
  isAuthenticated: boolean;
  children: React.ReactNode;
}) {
  const [preferences, setPreferences] =
    useState<UserPreferences>(DEFAULT_PREFERENCES);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshPreferences = useCallback(async () => {
    if (!isAuthenticated) {
      setPreferences(DEFAULT_PREFERENCES);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const overview = await api.getSettings();
      if (overview.preferences) {
        setPreferences(overview.preferences);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load saved preferences."
      );
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    void refreshPreferences();
  }, [refreshPreferences]);

  useEffect(() => {
    document.documentElement.classList.toggle(
      "cg-compact-tables",
      Boolean(preferences.compact_table_density)
    );
  }, [preferences.compact_table_density]);

  const updatePreferences = useCallback(
    async (next: UserPreferences): Promise<UserPreferences> => {
      setSaving(true);
      setError(null);
      try {
        const saved = await api.updateSettingsPreferences(next);
        setPreferences(saved);
        return saved;
      } catch (err) {
        const message =
          err instanceof Error
            ? err.message
            : "Failed to save preferences to SQLite.";
        setError(message);
        throw new Error(message);
      } finally {
        setSaving(false);
      }
    },
    []
  );

  const value = useMemo(
    () => ({
      preferences,
      loading,
      saving,
      error,
      updatePreferences,
      refreshPreferences,
    }),
    [preferences, loading, saving, error, updatePreferences, refreshPreferences]
  );

  return (
    <PreferencesContext.Provider value={value}>
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences(): PreferencesContextValue {
  return useContext(PreferencesContext);
}
