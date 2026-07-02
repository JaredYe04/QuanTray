import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { useTranslation } from "react-i18next";
import { usePreferences } from "../context/PreferencesContext";
import type { UserPreferences } from "../lib/preferences";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { LogPanel } from "@/components/settings/LogPanel";

interface SettingsState {
  broker: string;
  apiKey: string;
  apiSecret: string;
  maxPositionPct: number;
  maxDailyLossPct: number;
  maxDrawdownPct: number;
  maxOrderSize: number;
}

const STORAGE_KEY = "quantray-settings";

const defaults: SettingsState = {
  broker: "paper",
  apiKey: "",
  apiSecret: "",
  maxPositionPct: 30,
  maxDailyLossPct: 5,
  maxDrawdownPct: 15,
  maxOrderSize: 10000,
};

function loadSettings(): SettingsState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return { ...defaults, ...JSON.parse(raw) };
  } catch {
    // ignore
  }
  return defaults;
}

export function Settings() {
  const { t } = useTranslation();
  const { preferences, updatePreferences } = usePreferences();
  const [settings, setSettings] = useState<SettingsState>(loadSettings);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!saved) return;
    const timer = setTimeout(() => setSaved(false), 2000);
    return () => clearTimeout(timer);
  }, [saved]);

  const handleSave = () => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    setSaved(true);
  };

  const update = <K extends keyof SettingsState>(key: K, value: SettingsState[K]) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
  };

  const updatePreference = <K extends keyof UserPreferences>(
    key: K,
    value: UserPreferences[K],
  ) => {
    updatePreferences({ [key]: value });
  };

  return (
    <div className="flex flex-col gap-5 p-5">
      <div>
        <h2>{t("nav.settings")}</h2>
        <p className="text-sm text-muted-foreground">{t("settings.pageDescription")}</p>
      </div>

      <div className="grid max-w-3xl gap-5">
        <Card>
          <CardHeader>
            <CardTitle>{t("settings.appearance")}</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <Label>{t("settings.language")}</Label>
              <Select
                value={preferences.locale}
                onValueChange={(v) =>
                  updatePreference("locale", v as UserPreferences["locale"])
                }
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="zh-CN">{t("settings.localeZhCN")}</SelectItem>
                  <SelectItem value="en">{t("settings.localeEn")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label>{t("settings.fontSize")}</Label>
              <Select
                value={preferences.fontSize}
                onValueChange={(v) =>
                  updatePreference("fontSize", v as UserPreferences["fontSize"])
                }
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="sm">{t("settings.fontSizeSm")}</SelectItem>
                  <SelectItem value="md">{t("settings.fontSizeMd")}</SelectItem>
                  <SelectItem value="lg">{t("settings.fontSizeLg")}</SelectItem>
                  <SelectItem value="xl">{t("settings.fontSizeXl")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label>{t("settings.theme")}</Label>
              <Select
                value={preferences.theme}
                onValueChange={(v) =>
                  updatePreference("theme", v as UserPreferences["theme"])
                }
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="light">{t("settings.themeLight")}</SelectItem>
                  <SelectItem value="dark">{t("settings.themeDark")}</SelectItem>
                  <SelectItem value="system">{t("settings.themeSystem")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label>{t("settings.priceColorScheme")}</Label>
              <Select
                value={preferences.priceColorScheme}
                onValueChange={(v) =>
                  updatePreference(
                    "priceColorScheme",
                    v as UserPreferences["priceColorScheme"],
                  )
                }
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="cn">{t("settings.priceColorCn")}</SelectItem>
                  <SelectItem value="us">{t("settings.priceColorUs")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>{t("settings.broker")}</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4">
            <div className="flex flex-col gap-2">
              <Label>{t("settings.broker")}</Label>
              <Select value={settings.broker} onValueChange={(v) => update("broker", v)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="paper">{t("settings.brokerPaper")}</SelectItem>
                  <SelectItem value="alpaca">{t("settings.brokerAlpaca")}</SelectItem>
                  <SelectItem value="ibkr">{t("settings.brokerIbkr")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="api-key">{t("settings.apiKey")}</Label>
              <Input
                id="api-key"
                type="password"
                placeholder={t("settings.apiKey")}
                value={settings.apiKey}
                onChange={(e) => update("apiKey", e.target.value)}
              />
              <p className="text-xs text-muted-foreground">{t("settings.apiKeyHint")}</p>
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="api-secret">{t("settings.apiSecret")}</Label>
              <Input
                id="api-secret"
                type="password"
                placeholder={t("settings.apiSecret")}
                value={settings.apiSecret}
                onChange={(e) => update("apiSecret", e.target.value)}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>{t("settings.riskParams")}</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <Label htmlFor="max-position">{t("settings.maxPosition")}</Label>
              <Input
                id="max-position"
                type="number"
                min={1}
                max={100}
                value={settings.maxPositionPct}
                onChange={(e) => update("maxPositionPct", Number(e.target.value))}
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="max-daily-loss">{t("settings.maxDailyLoss")}</Label>
              <Input
                id="max-daily-loss"
                type="number"
                min={1}
                max={100}
                value={settings.maxDailyLossPct}
                onChange={(e) => update("maxDailyLossPct", Number(e.target.value))}
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="max-drawdown">{t("settings.maxDrawdown")}</Label>
              <Input
                id="max-drawdown"
                type="number"
                min={1}
                max={100}
                value={settings.maxDrawdownPct}
                onChange={(e) => update("maxDrawdownPct", Number(e.target.value))}
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="max-order">{t("settings.maxOrderSize")}</Label>
              <Input
                id="max-order"
                type="number"
                min={100}
                value={settings.maxOrderSize}
                onChange={(e) => update("maxOrderSize", Number(e.target.value))}
              />
            </div>
          </CardContent>
        </Card>

        <LogPanel />

        <Button onClick={handleSave} className="w-fit" size="lg">
          <Save className="size-4" />
          {saved ? `${t("common.save")}!` : t("common.save")}
        </Button>

        <Card>
          <CardHeader>
            <CardTitle>{t("settings.disclaimer")}</CardTitle>
          </CardHeader>
          <CardContent>
            <CardDescription className="text-sm leading-relaxed">
              {t("settings.disclaimerText")}
            </CardDescription>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
