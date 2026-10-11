import React, { useEffect, useMemo, useState } from "react";
import { Card, Col, Form, Row, Table } from "react-bootstrap";
import {
  Crop,
  DemandEntry,
  FarmingApi,
  FarmingApiDemandListPlanningBasisEnum,
  FarmingPickupLocation,
  FarmingProduct,
  ShareContent,
} from "../../api-client";
import ConfirmDeleteModal from "../../components/ConfirmDeleteModal";
import PlaceholderTableRows from "../../components/PlaceholderTableRows";
import TapirButton from "../../components/TapirButton";
import TapirToastContainer from "../../components/TapirToastContainer";
import env from "../../env.ts";
import { useApi } from "../../hooks/useApi";
import ColorDot from "../components/ColorDot";
import { useFarmingToasts } from "../components/FarmingToasts";
import ShareContentModal from "../components/ShareContentModal";
import type { FarmingPageProps } from "../mountFarmingPage";
import {
  addDays,
  formatDate,
  fromIsoDate,
  mondayOf,
  today,
  toIsoDate,
} from "../utils/dates";
import { formatQuantity, HARVEST_UNIT_LABELS } from "../utils/labels";

const DEFAULT_WEEKS = 8;
const DEFAULT_BASIS = "default";

interface WeekColumn {
  key: string;
  year: number;
  week: number;
  deliveryDate: Date;
}

const DemandPage: React.FC<FarmingPageProps> = ({ csrfToken }) => {
  const api = useApi(FarmingApi, csrfToken);
  const { toastDatas, setToastDatas, showError } = useFarmingToasts();

  const [crops, setCrops] = useState<Crop[]>([]);
  const [products, setProducts] = useState<FarmingProduct[]>([]);
  const [locations, setLocations] = useState<FarmingPickupLocation[]>([]);
  const [shareContents, setShareContents] = useState<ShareContent[]>([]);
  const [shareContentModal, setShareContentModal] = useState<{
    shareContent: ShareContent | null;
  } | null>(null);
  const [toDelete, setToDelete] = useState<ShareContent | null>(null);

  const [startDate, setStartDate] = useState(toIsoDate(mondayOf(today())));
  const [endDate, setEndDate] = useState(
    toIsoDate(addDays(mondayOf(today()), DEFAULT_WEEKS * 7 - 1)),
  );
  const [locationId, setLocationId] = useState("");
  const [basis, setBasis] = useState(DEFAULT_BASIS);
  const [demand, setDemand] = useState<DemandEntry[]>([]);
  const [demandLoading, setDemandLoading] = useState(false);

  useEffect(() => {
    Promise.all([
      api.farmingApiCropsList(),
      api.farmingApiProductsList(),
      api.farmingApiPickupLocationsList(),
    ])
      .then(([cropList, productList, locationList]) => {
        setCrops(cropList.filter((crop) => crop.isActive));
        setProducts(productList);
        setLocations(locationList);
      })
      .catch((error) => showError(error, "Daten konnten nicht geladen werden"));
    loadShareContents();
  }, []);

  useEffect(() => {
    loadDemand();
  }, [startDate, endDate, locationId, basis]);

  function loadShareContents() {
    api
      .farmingApiShareContentsList()
      .then(setShareContents)
      .catch((error) =>
        showError(error, "Anteilsinhalte konnten nicht geladen werden"),
      );
  }

  function demandParams() {
    return {
      startDate: fromIsoDate(startDate),
      endDate: fromIsoDate(endDate),
      pickupLocationId: locationId || undefined,
      planningBasis:
        basis === DEFAULT_BASIS
          ? undefined
          : (basis as FarmingApiDemandListPlanningBasisEnum),
    };
  }

  function loadDemand() {
    if (!startDate || !endDate || startDate > endDate) return;
    setDemandLoading(true);
    api
      .farmingApiDemandList(demandParams())
      .then(setDemand)
      .catch((error) =>
        showError(error, "Bedarf konnte nicht berechnet werden"),
      )
      .finally(() => setDemandLoading(false));
  }

  function csvUrl() {
    const params = new URLSearchParams({
      start_date: startDate,
      end_date: endDate,
    });
    if (locationId) params.set("pickup_location_id", locationId);
    if (basis !== DEFAULT_BASIS) params.set("planning_basis", basis);
    return `${env.REACT_APP_API_ROOT}/farming/api/demand/csv/?${params}`;
  }

  function confirmDelete() {
    if (!toDelete?.id) return;
    api
      .farmingApiShareContentsDestroy({ id: toDelete.id })
      .then(() => {
        loadShareContents();
        loadDemand();
      })
      .catch((error) =>
        showError(error, "Anteilsinhalt konnte nicht gelöscht werden"),
      )
      .finally(() => setToDelete(null));
  }

  const cropsById = useMemo<Record<string, Crop>>(
    () => Object.fromEntries(crops.map((crop) => [crop.id, crop])),
    [crops],
  );
  const productsById = useMemo<Record<string, FarmingProduct>>(
    () => Object.fromEntries(products.map((product) => [product.id, product])),
    [products],
  );

  const weeks: WeekColumn[] = useMemo(() => {
    const columns: WeekColumn[] = [];
    const seen = new Set<string>();
    for (const entry of demand) {
      const key = `${entry.year}-${entry.week}`;
      if (!seen.has(key)) {
        seen.add(key);
        columns.push({
          key,
          year: entry.year,
          week: entry.week,
          deliveryDate: entry.deliveryDate,
        });
      }
    }
    return columns.sort((a, b) => a.year - b.year || a.week - b.week);
  }, [demand]);

  const matrix = useMemo(() => {
    const result: Record<string, Record<string, number>> = {};
    for (const entry of demand) {
      const row = (result[entry.cropId] ??= {});
      const key = `${entry.year}-${entry.week}`;
      row[key] = (row[key] ?? 0) + parseFloat(entry.quantity);
    }
    return result;
  }, [demand]);

  const cropIdsWithDemand = Object.keys(matrix).sort((a, b) =>
    (cropsById[a]?.name ?? "").localeCompare(cropsById[b]?.name ?? ""),
  );

  return (
    <>
      <h2 className="mt-4 mb-3">Anteilsinhalt & Bedarf</h2>
      <Row className="g-3">
        <Col xl={5}>
          <Card>
            <Card.Header className="d-flex align-items-center">
              <span>Anteilsinhalt je Lieferung</span>
              <div className="ms-auto">
                <TapirButton
                  variant="primary"
                  size="sm"
                  icon="add"
                  text="Inhalt"
                  disabled={crops.length === 0 || products.length === 0}
                  onClick={() => setShareContentModal({ shareContent: null })}
                />
              </div>
            </Card.Header>
            <Table hover responsive size="sm" className="mb-0">
              <thead>
                <tr>
                  <th>Produkt</th>
                  <th>Kultur</th>
                  <th className="text-end">Menge</th>
                  <th>Zeitraum</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {shareContents.length === 0 && (
                  <tr>
                    <td colSpan={5} className="text-muted">
                      Noch kein Anteilsinhalt festgelegt. Ohne Anteilsinhalt
                      kann kein Bedarf berechnet werden.
                    </td>
                  </tr>
                )}
                {shareContents.map((content) => {
                  const crop = cropsById[content.crop];
                  return (
                    <tr
                      key={content.id}
                      className="tr-clickable"
                      onClick={() =>
                        setShareContentModal({ shareContent: content })
                      }
                    >
                      <td>{productsById[content.product]?.name ?? "–"}</td>
                      <td>
                        {crop && <ColorDot color={crop.color ?? "#ccc"} />}{" "}
                        {crop?.name ?? "–"}
                      </td>
                      <td className="text-end">
                        {formatQuantity(content.quantityPerShare)}{" "}
                        {crop?.harvestUnit &&
                          HARVEST_UNIT_LABELS[crop.harvestUnit]}
                      </td>
                      <td>
                        {formatDate(content.validFrom)} –{" "}
                        {formatDate(content.validTo)}
                      </td>
                      <td onClick={(e) => e.stopPropagation()}>
                        <TapirButton
                          variant="outline-danger"
                          size="sm"
                          icon="delete"
                          tooltip="Löschen"
                          onClick={() => setToDelete(content)}
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          </Card>
        </Col>
        <Col xl={7}>
          <Card>
            <Card.Header>
              <Row className="g-2 align-items-end">
                <Col sm={6} md={3}>
                  <Form.Label className="small mb-0">Von</Form.Label>
                  <Form.Control
                    size="sm"
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                  />
                </Col>
                <Col sm={6} md={3}>
                  <Form.Label className="small mb-0">Bis</Form.Label>
                  <Form.Control
                    size="sm"
                    type="date"
                    min={startDate}
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                  />
                </Col>
                <Col sm={6} md={3}>
                  <Form.Label className="small mb-0">Verteilstation</Form.Label>
                  <Form.Select
                    size="sm"
                    value={locationId}
                    onChange={(e) => setLocationId(e.target.value)}
                  >
                    <option value="">Alle</option>
                    {locations.map((location) => (
                      <option key={location.id} value={location.id}>
                        {location.name}
                      </option>
                    ))}
                  </Form.Select>
                </Col>
                <Col sm={6} md={3}>
                  <Form.Label className="small mb-0">Grundlage</Form.Label>
                  <Form.Select
                    size="sm"
                    value={basis}
                    onChange={(e) => setBasis(e.target.value)}
                  >
                    <option value={DEFAULT_BASIS}>Wie eingestellt</option>
                    <option
                      value={
                        FarmingApiDemandListPlanningBasisEnum.Subscriptions
                      }
                    >
                      Verträge
                    </option>
                    <option
                      value={FarmingApiDemandListPlanningBasisEnum.Capacity}
                    >
                      Kapazität
                    </option>
                  </Form.Select>
                </Col>
              </Row>
            </Card.Header>
            <Card.Body className="p-0">
              <div style={{ overflowX: "auto" }}>
                <Table size="sm" hover className="mb-0">
                  <thead>
                    <tr>
                      <th>Kultur</th>
                      {weeks.map((week) => (
                        <th
                          key={week.key}
                          className="text-end"
                          title={`Liefertag ${formatDate(week.deliveryDate)}`}
                        >
                          KW {week.week}
                        </th>
                      ))}
                      <th className="text-end">Summe</th>
                    </tr>
                  </thead>
                  <tbody>
                    {demandLoading ? (
                      <PlaceholderTableRows
                        nbRows={5}
                        nbColumns={4}
                        size="xs"
                      />
                    ) : (
                      cropIdsWithDemand.map((cropId) => {
                        const crop = cropsById[cropId];
                        const unit =
                          crop?.harvestUnit &&
                          HARVEST_UNIT_LABELS[crop.harvestUnit];
                        const total = Object.values(matrix[cropId]).reduce(
                          (sum, value) => sum + value,
                          0,
                        );
                        return (
                          <tr key={cropId}>
                            <td style={{ whiteSpace: "nowrap" }}>
                              {crop && (
                                <ColorDot color={crop.color ?? "#ccc"} />
                              )}{" "}
                              {crop?.name ?? cropId}{" "}
                              <span className="text-muted small">{unit}</span>
                            </td>
                            {weeks.map((week) => (
                              <td key={week.key} className="text-end">
                                {matrix[cropId][week.key] !== undefined
                                  ? formatQuantity(matrix[cropId][week.key])
                                  : ""}
                              </td>
                            ))}
                            <td className="text-end fw-bold">
                              {formatQuantity(total)}
                            </td>
                          </tr>
                        );
                      })
                    )}
                    {!demandLoading && cropIdsWithDemand.length === 0 && (
                      <tr>
                        <td colSpan={weeks.length + 2} className="text-muted">
                          Kein Bedarf im gewählten Zeitraum.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </Table>
              </div>
            </Card.Body>
            <Card.Footer className="d-flex justify-content-between align-items-center">
              <span className="small text-muted">
                inkl. Sicherheitszuschlag und erwarteter Joker laut
                Einstellungen
              </span>
              <a className="btn btn-sm btn-outline-secondary" href={csvUrl()}>
                <span className="material-icons" style={{ fontSize: 16 }}>
                  download
                </span>{" "}
                CSV
              </a>
            </Card.Footer>
          </Card>
        </Col>
      </Row>

      <ShareContentModal
        show={shareContentModal !== null}
        shareContent={shareContentModal?.shareContent ?? null}
        products={products}
        crops={crops}
        api={api}
        onClose={() => setShareContentModal(null)}
        onSaved={() => {
          loadShareContents();
          loadDemand();
        }}
        onError={showError}
      />
      <ConfirmDeleteModal
        open={toDelete !== null}
        message="Diesen Anteilsinhalt wirklich löschen?"
        onConfirm={confirmDelete}
        onCancel={() => setToDelete(null)}
      />
      <TapirToastContainer
        toastDatas={toastDatas}
        setToastDatas={setToastDatas}
      />
    </>
  );
};

export default DemandPage;
