import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api } from "../lib/api";
import { LoadingSpinner } from "../components/LoadingSpinner";
import {
  strategyDisplayDescription,
  strategyDisplayName,
  strategyParamLabel,
} from "@/lib/strategyI18n";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export function Strategies() {
  const { t } = useTranslation();

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["strategies"],
    queryFn: api.getStrategies,
  });

  if (isLoading) {
    return <LoadingSpinner message={t("strategies.loading")} />;
  }

  return (
    <div className="flex flex-col gap-4 p-4">
      <div>
        <h2>{t("strategies.title")}</h2>
        <p className="text-xs text-muted-foreground">{t("strategies.description")}</p>
      </div>

      {isError && (
        <div className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
          {t("strategies.loadError", { message: (error as Error).message })}
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {(data ?? []).map((strategy) => (
          <Card key={strategy.name}>
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <CardTitle>{strategyDisplayName(strategy.name, t)}</CardTitle>
                <span className="shrink-0 text-[10px] text-muted-foreground">
                  {t("strategies.version", { version: strategy.version })}
                </span>
              </div>
              <CardDescription>
                {strategyDisplayDescription(strategy.name, strategy.description, t)}
              </CardDescription>
            </CardHeader>
            {Object.keys(strategy.params).length > 0 && (
              <CardContent>
                <h4 className="mb-2 text-xs font-medium text-muted-foreground">
                  {t("strategies.parameters")}
                </h4>
                <div className="grid gap-1.5">
                  {Object.entries(strategy.params).map(([key, value]) => (
                    <div
                      key={key}
                      className="flex items-center justify-between rounded-md bg-secondary/60 px-2 py-1 text-xs"
                    >
                      <span className="text-muted-foreground">
                        {strategyParamLabel(strategy.name, key, t)}
                      </span>
                      <span className="font-medium tabular-nums">{String(value)}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            )}
          </Card>
        ))}
      </div>

      {data?.length === 0 && (
        <Card>
          <CardContent className="py-8 text-center text-xs text-muted-foreground">
            {t("strategies.noStrategies")}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
