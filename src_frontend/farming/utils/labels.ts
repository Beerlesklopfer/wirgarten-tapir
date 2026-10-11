import { DefaultMethodEnum, HarvestUnitEnum } from "../../api-client";

export const HARVEST_UNIT_LABELS: Record<HarvestUnitEnum, string> = {
  [HarvestUnitEnum.G]: "g",
  [HarvestUnitEnum.Kg]: "kg",
  [HarvestUnitEnum.S]: "Stück",
  [HarvestUnitEnum.B]: "Bund",
};

export const METHOD_LABELS: Record<DefaultMethodEnum, string> = {
  [DefaultMethodEnum.Direct]: "Direktsaat",
  [DefaultMethodEnum.Transplant]: "Pflanzung",
};

export function formatQuantity(value: string | number): string {
  const number = typeof value === "string" ? parseFloat(value) : value;
  return number.toLocaleString("de-DE", { maximumFractionDigits: 2 });
}
