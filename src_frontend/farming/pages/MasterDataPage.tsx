import React, { useEffect, useMemo, useState } from "react";
import { Badge, Card, Form, Tab, Table, Tabs } from "react-bootstrap";
import { Crop, FarmingApi, PlantFamily } from "../../api-client";
import ConfirmDeleteModal from "../../components/ConfirmDeleteModal";
import PlaceholderTableRows from "../../components/PlaceholderTableRows";
import TapirButton from "../../components/TapirButton";
import TapirToastContainer from "../../components/TapirToastContainer";
import { useApi } from "../../hooks/useApi";
import ColorDot from "../components/ColorDot";
import CropFormModal from "../components/CropFormModal";
import FamilyFormModal from "../components/FamilyFormModal";
import { useFarmingToasts } from "../components/FarmingToasts";
import type { FarmingPageProps } from "../mountFarmingPage";
import { HARVEST_UNIT_LABELS, METHOD_LABELS } from "../utils/labels";

const MasterDataPage: React.FC<FarmingPageProps> = ({ csrfToken }) => {
  const api = useApi(FarmingApi, csrfToken);
  const { toastDatas, setToastDatas, showError, showSuccess } =
    useFarmingToasts();

  const [crops, setCrops] = useState<Crop[]>([]);
  const [families, setFamilies] = useState<PlantFamily[]>([]);
  const [loading, setLoading] = useState(true);
  const [importing, setImporting] = useState(false);
  const [search, setSearch] = useState("");
  const [cropModal, setCropModal] = useState<{ crop: Crop | null } | null>(
    null,
  );
  const [familyModal, setFamilyModal] = useState<{
    family: PlantFamily | null;
  } | null>(null);
  const [toDelete, setToDelete] = useState<Crop | PlantFamily | null>(null);

  useEffect(() => {
    load();
  }, []);

  function load() {
    setLoading(true);
    Promise.all([api.farmingApiCropsList(), api.farmingApiPlantFamiliesList()])
      .then(([cropList, familyList]) => {
        setCrops(cropList);
        setFamilies(familyList);
      })
      .catch((error) =>
        showError(error, "Stammdaten konnten nicht geladen werden"),
      )
      .finally(() => setLoading(false));
  }

  function importTemplates() {
    setImporting(true);
    api
      .farmingApiImportTemplatesCreate({})
      .then((result) => {
        showSuccess(
          "Startsatz importiert",
          `${result.familiesCreated} Familien und ${result.cropsCreated} Kulturen neu angelegt, ${result.cropsSkipped} vorhandene Kulturen unverändert.`,
        );
        load();
      })
      .catch((error) => showError(error, "Import fehlgeschlagen"))
      .finally(() => setImporting(false));
  }

  function confirmDelete() {
    if (!toDelete?.id) return;
    const isCrop = "family" in toDelete;
    const request = isCrop
      ? api.farmingApiCropsDestroy({ id: toDelete.id })
      : api.farmingApiPlantFamiliesDestroy({ id: toDelete.id });
    request
      .then(load)
      .catch((error) =>
        showError(
          error,
          isCrop
            ? "Kultur konnte nicht gelöscht werden"
            : "Familie konnte nicht gelöscht werden (noch Kulturen zugeordnet?)",
        ),
      )
      .finally(() => setToDelete(null));
  }

  const familiesById = useMemo<Record<string, PlantFamily>>(
    () => Object.fromEntries(families.map((family) => [family.id, family])),
    [families],
  );
  const filteredCrops = crops.filter((crop) =>
    `${crop.name} ${crop.familyName}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  );

  return (
    <>
      <div className="d-flex justify-content-between align-items-center mt-4 mb-3 flex-wrap gap-2">
        <h2 className="mb-0">Kulturen & Familien</h2>
        <TapirButton
          variant="outline-primary"
          icon="download"
          text="Startsatz importieren"
          size="sm"
          loading={importing}
          tooltip="Legt fehlende Pflanzenfamilien und Kulturen aus dem mitgelieferten Startsatz an. Eigene Änderungen bleiben erhalten."
          onClick={importTemplates}
        />
      </div>
      <Tabs defaultActiveKey="crops" className="mb-3">
        <Tab eventKey="crops" title={`Kulturen (${crops.length})`}>
          <Card>
            <Card.Header className="d-flex gap-2 align-items-center">
              <Form.Control
                size="sm"
                placeholder="Suchen…"
                style={{ maxWidth: "20em" }}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <div className="ms-auto">
                <TapirButton
                  variant="primary"
                  size="sm"
                  icon="add"
                  text="Kultur"
                  disabled={families.length === 0}
                  tooltip={
                    families.length === 0
                      ? "Zuerst eine Pflanzenfamilie anlegen oder den Startsatz importieren"
                      : undefined
                  }
                  onClick={() => setCropModal({ crop: null })}
                />
              </div>
            </Card.Header>
            <Table hover responsive className="mb-0">
              <thead>
                <tr>
                  <th>Kultur</th>
                  <th>Familie</th>
                  <th>Verfahren</th>
                  <th className="text-end">Anzucht</th>
                  <th className="text-end">Bis Ernte</th>
                  <th className="text-end">Ernte (Wo.)</th>
                  <th className="text-end">Abstand</th>
                  <th className="text-end">Ertrag/Pfl.</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <PlaceholderTableRows nbRows={8} nbColumns={9} size="xs" />
                ) : (
                  filteredCrops.map((crop) => (
                    <tr
                      key={crop.id}
                      className="tr-clickable"
                      onClick={() => setCropModal({ crop })}
                    >
                      <td>
                        <ColorDot color={crop.color ?? "#ccc"} /> {crop.name}{" "}
                        {crop.isStorable && (
                          <Badge bg="secondary" title="Lagerkultur">
                            Lager
                          </Badge>
                        )}
                        {!crop.isActive && (
                          <Badge bg="light" text="dark">
                            inaktiv
                          </Badge>
                        )}
                      </td>
                      <td>
                        <ColorDot
                          color={familiesById[crop.family]?.color ?? "#ccc"}
                        />{" "}
                        {crop.familyName}
                      </td>
                      <td>
                        {crop.defaultMethod &&
                          METHOD_LABELS[crop.defaultMethod]}
                      </td>
                      <td className="text-end">{crop.daysInNursery} T</td>
                      <td className="text-end">{crop.daysToHarvest} T</td>
                      <td className="text-end">{crop.harvestWeeks}</td>
                      <td className="text-end">
                        {crop.rowSpacingCm} × {crop.plantSpacingCm} cm
                      </td>
                      <td className="text-end">
                        {parseFloat(crop.yieldPerPlant).toLocaleString("de-DE")}{" "}
                        {crop.harvestUnit &&
                          HARVEST_UNIT_LABELS[crop.harvestUnit]}
                      </td>
                      <td
                        className="text-end"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <TapirButton
                          variant="outline-danger"
                          size="sm"
                          icon="delete"
                          tooltip="Kultur löschen"
                          onClick={() => setToDelete(crop)}
                        />
                      </td>
                    </tr>
                  ))
                )}
                {!loading && crops.length === 0 && (
                  <tr>
                    <td colSpan={9} className="text-muted">
                      Noch keine Kulturen. Mit „Startsatz importieren“ werden
                      gängige Solawi-Kulturen mit Richtwerten angelegt.
                    </td>
                  </tr>
                )}
              </tbody>
            </Table>
          </Card>
        </Tab>
        <Tab
          eventKey="families"
          title={`Pflanzenfamilien (${families.length})`}
        >
          <Card>
            <Card.Header className="d-flex">
              <div className="ms-auto">
                <TapirButton
                  variant="primary"
                  size="sm"
                  icon="add"
                  text="Familie"
                  onClick={() => setFamilyModal({ family: null })}
                />
              </div>
            </Card.Header>
            <Table hover responsive className="mb-0">
              <thead>
                <tr>
                  <th>Familie</th>
                  <th>Botanisch</th>
                  <th className="text-end">Anbaupause</th>
                  <th className="text-end">Kulturen</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {families.map((family) => (
                  <tr
                    key={family.id}
                    className="tr-clickable"
                    onClick={() => setFamilyModal({ family })}
                  >
                    <td>
                      <ColorDot color={family.color ?? "#ccc"} /> {family.name}
                    </td>
                    <td>
                      <i>{family.botanicalName}</i>
                    </td>
                    <td className="text-end">
                      {family.rotationBreakYears} Jahre
                    </td>
                    <td className="text-end">
                      {crops.filter((crop) => crop.family === family.id).length}
                    </td>
                    <td
                      className="text-end"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <TapirButton
                        variant="outline-danger"
                        size="sm"
                        icon="delete"
                        tooltip="Familie löschen"
                        onClick={() => setToDelete(family)}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        </Tab>
      </Tabs>

      <CropFormModal
        show={cropModal !== null}
        crop={cropModal?.crop ?? null}
        families={families}
        api={api}
        onClose={() => setCropModal(null)}
        onSaved={load}
        onError={showError}
      />
      <FamilyFormModal
        show={familyModal !== null}
        family={familyModal?.family ?? null}
        api={api}
        onClose={() => setFamilyModal(null)}
        onSaved={load}
        onError={showError}
      />
      <ConfirmDeleteModal
        open={toDelete !== null}
        message={`„${toDelete?.name}“ wirklich löschen?`}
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

export default MasterDataPage;
