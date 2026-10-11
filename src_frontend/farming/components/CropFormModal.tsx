import React, { useEffect, useState } from "react";
import { Col, Form, Modal, Row, Table } from "react-bootstrap";
import {
  Crop,
  CropRequest,
  DefaultMethodEnum,
  FarmingApi,
  HarvestUnitEnum,
  PlantFamily,
  Variety,
} from "../../api-client";
import TapirButton from "../../components/TapirButton";
import { HARVEST_UNIT_LABELS, METHOD_LABELS } from "../utils/labels";

interface CropFormModalProps {
  show: boolean;
  crop: Crop | null;
  families: PlantFamily[];
  api: FarmingApi;
  onClose: () => void;
  onSaved: () => void;
  onError: (error: unknown, message: string) => void;
}

const EMPTY_CROP: CropRequest = {
  name: "",
  family: "",
  color: "#4caf50",
  harvestUnit: HarvestUnitEnum.Kg,
  defaultMethod: DefaultMethodEnum.Transplant,
  daysInNursery: 0,
  daysToHarvest: 60,
  harvestWeeks: 1,
  rowSpacingCm: 30,
  plantSpacingCm: 25,
  rowsPerBed: 3,
  yieldPerPlant: "0.5",
  lossPercent: 10,
  seedsPerHole: 1,
  thousandKernelWeightG: null,
  germinationPercent: 85,
  isStorable: false,
  notes: "",
  isActive: true,
};

type NumberField =
  | "daysInNursery"
  | "daysToHarvest"
  | "harvestWeeks"
  | "rowSpacingCm"
  | "plantSpacingCm"
  | "rowsPerBed"
  | "lossPercent"
  | "seedsPerHole"
  | "germinationPercent";

const NUMBER_FIELDS: { field: NumberField; label: string; min: number }[] = [
  { field: "daysInNursery", label: "Anzucht (Tage)", min: 0 },
  { field: "daysToHarvest", label: "Bis Erntebeginn (Tage)", min: 1 },
  { field: "harvestWeeks", label: "Erntedauer (Wochen)", min: 1 },
  { field: "rowSpacingCm", label: "Reihenabstand (cm)", min: 1 },
  { field: "plantSpacingCm", label: "Abstand in der Reihe (cm)", min: 1 },
  { field: "rowsPerBed", label: "Reihen je Beet", min: 1 },
  { field: "lossPercent", label: "Ausfall (%)", min: 0 },
  { field: "seedsPerHole", label: "Korn je Saatstelle", min: 1 },
  { field: "germinationPercent", label: "Keimfähigkeit (%)", min: 0 },
];

const CropFormModal: React.FC<CropFormModalProps> = ({
  show,
  crop,
  families,
  api,
  onClose,
  onSaved,
  onError,
}) => {
  const [form, setForm] = useState<CropRequest>(EMPTY_CROP);
  const [saving, setSaving] = useState(false);
  const [varieties, setVarieties] = useState<Variety[]>([]);
  const [newVarietyName, setNewVarietyName] = useState("");
  const [newVarietySupplier, setNewVarietySupplier] = useState("");

  useEffect(() => {
    if (!show) return;
    setForm(
      crop ? { ...crop } : { ...EMPTY_CROP, family: families[0]?.id ?? "" },
    );
    setNewVarietyName("");
    setNewVarietySupplier("");
    if (crop?.id) {
      loadVarieties(crop.id);
    } else {
      setVarieties([]);
    }
  }, [show, crop]);

  function loadVarieties(cropId: string) {
    api
      .farmingApiVarietiesList({ crop: cropId })
      .then(setVarieties)
      .catch((error) => onError(error, "Sorten konnten nicht geladen werden"));
  }

  function update<K extends keyof CropRequest>(key: K, value: CropRequest[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function save(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    const request = crop?.id
      ? api.farmingApiCropsUpdate({ id: crop.id, cropRequest: form })
      : api.farmingApiCropsCreate({ cropRequest: form });
    request
      .then(() => {
        onSaved();
        onClose();
      })
      .catch((error) =>
        onError(error, "Kultur konnte nicht gespeichert werden"),
      )
      .finally(() => setSaving(false));
  }

  function addVariety() {
    if (!crop?.id || !newVarietyName.trim()) return;
    api
      .farmingApiVarietiesCreate({
        varietyRequest: {
          crop: crop.id,
          name: newVarietyName.trim(),
          supplier: newVarietySupplier.trim(),
        },
      })
      .then(() => {
        setNewVarietyName("");
        setNewVarietySupplier("");
        loadVarieties(crop.id!);
      })
      .catch((error) => onError(error, "Sorte konnte nicht angelegt werden"));
  }

  function deleteVariety(variety: Variety) {
    api
      .farmingApiVarietiesDestroy({ id: variety.id! })
      .then(() => loadVarieties(crop!.id!))
      .catch((error) => onError(error, "Sorte konnte nicht gelöscht werden"));
  }

  return (
    <Modal show={show} onHide={onClose} size="lg">
      <Form onSubmit={save}>
        <Modal.Header closeButton>
          <Modal.Title>
            {crop ? `Kultur bearbeiten: ${crop.name}` : "Neue Kultur"}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Row className="g-2">
            <Col md={5}>
              <Form.Label>Name</Form.Label>
              <Form.Control
                required
                value={form.name}
                onChange={(e) => update("name", e.target.value)}
              />
            </Col>
            <Col md={5}>
              <Form.Label>Pflanzenfamilie</Form.Label>
              <Form.Select
                required
                value={form.family}
                onChange={(e) => update("family", e.target.value)}
              >
                {families.map((family) => (
                  <option key={family.id} value={family.id}>
                    {family.name}
                  </option>
                ))}
              </Form.Select>
            </Col>
            <Col md={2}>
              <Form.Label>Farbe</Form.Label>
              <Form.Control
                type="color"
                value={form.color}
                onChange={(e) => update("color", e.target.value)}
              />
            </Col>
            <Col md={4}>
              <Form.Label>Ernteeinheit</Form.Label>
              <Form.Select
                value={form.harvestUnit}
                onChange={(e) =>
                  update("harvestUnit", e.target.value as HarvestUnitEnum)
                }
              >
                {Object.values(HarvestUnitEnum).map((unit) => (
                  <option key={unit} value={unit}>
                    {HARVEST_UNIT_LABELS[unit]}
                  </option>
                ))}
              </Form.Select>
            </Col>
            <Col md={4}>
              <Form.Label>Anbauverfahren</Form.Label>
              <Form.Select
                value={form.defaultMethod}
                onChange={(e) =>
                  update("defaultMethod", e.target.value as DefaultMethodEnum)
                }
              >
                {Object.values(DefaultMethodEnum).map((method) => (
                  <option key={method} value={method}>
                    {METHOD_LABELS[method]}
                  </option>
                ))}
              </Form.Select>
            </Col>
            <Col md={4}>
              <Form.Label>Ertrag je Pflanze</Form.Label>
              <Form.Control
                type="number"
                step="0.001"
                min="0"
                required
                value={form.yieldPerPlant}
                onChange={(e) => update("yieldPerPlant", e.target.value)}
              />
            </Col>
            {NUMBER_FIELDS.map(({ field, label, min }) => (
              <Col md={4} key={field}>
                <Form.Label>{label}</Form.Label>
                <Form.Control
                  type="number"
                  min={min}
                  required
                  value={form[field] ?? ""}
                  onChange={(e) => update(field, Number(e.target.value))}
                />
              </Col>
            ))}
            <Col md={4}>
              <Form.Label>TKG (g)</Form.Label>
              <Form.Control
                type="number"
                step="0.001"
                min="0"
                value={form.thousandKernelWeightG ?? ""}
                onChange={(e) =>
                  update("thousandKernelWeightG", e.target.value || null)
                }
              />
            </Col>
            <Col md={4} className="d-flex align-items-end">
              <Form.Check
                id="crop-is-storable"
                label="Lagerkultur"
                checked={form.isStorable}
                onChange={(e) => update("isStorable", e.target.checked)}
              />
            </Col>
            <Col md={4} className="d-flex align-items-end">
              <Form.Check
                id="crop-is-active"
                label="Aktiv"
                checked={form.isActive}
                onChange={(e) => update("isActive", e.target.checked)}
              />
            </Col>
            <Col xs={12}>
              <Form.Label>Notizen</Form.Label>
              <Form.Control
                as="textarea"
                rows={2}
                value={form.notes}
                onChange={(e) => update("notes", e.target.value)}
              />
            </Col>
          </Row>

          {crop?.id && (
            <>
              <h5 className="mt-4">Sorten</h5>
              <Table size="sm" className="mb-2">
                <thead>
                  <tr>
                    <th>Sorte</th>
                    <th>Lieferant</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {varieties.length === 0 && (
                    <tr>
                      <td colSpan={3} className="text-muted">
                        Noch keine Sorten.
                      </td>
                    </tr>
                  )}
                  {varieties.map((variety) => (
                    <tr key={variety.id}>
                      <td>{variety.name}</td>
                      <td>{variety.supplier}</td>
                      <td className="text-end">
                        <TapirButton
                          variant="outline-danger"
                          size="sm"
                          icon="delete"
                          tooltip="Sorte löschen"
                          onClick={() => deleteVariety(variety)}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
              <Row className="g-2">
                <Col md={5}>
                  <Form.Control
                    placeholder="Neue Sorte"
                    value={newVarietyName}
                    onChange={(e) => setNewVarietyName(e.target.value)}
                  />
                </Col>
                <Col md={5}>
                  <Form.Control
                    placeholder="Lieferant"
                    value={newVarietySupplier}
                    onChange={(e) => setNewVarietySupplier(e.target.value)}
                  />
                </Col>
                <Col md={2}>
                  <TapirButton
                    variant="outline-primary"
                    size="sm"
                    icon="add"
                    text="Sorte"
                    onClick={addVariety}
                    disabled={!newVarietyName.trim()}
                  />
                </Col>
              </Row>
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          <TapirButton
            variant="outline-secondary"
            text="Abbrechen"
            onClick={onClose}
          />
          <TapirButton
            variant="primary"
            icon="save"
            text="Speichern"
            type="submit"
            loading={saving}
          />
        </Modal.Footer>
      </Form>
    </Modal>
  );
};

export default CropFormModal;
