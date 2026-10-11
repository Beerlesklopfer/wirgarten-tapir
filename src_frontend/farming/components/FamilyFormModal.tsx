import React, { useEffect, useState } from "react";
import { Col, Form, Modal, Row } from "react-bootstrap";
import { FarmingApi, PlantFamily, PlantFamilyRequest } from "../../api-client";
import TapirButton from "../../components/TapirButton";

interface FamilyFormModalProps {
  show: boolean;
  family: PlantFamily | null;
  api: FarmingApi;
  onClose: () => void;
  onSaved: () => void;
  onError: (error: unknown, message: string) => void;
}

const EMPTY_FAMILY: PlantFamilyRequest = {
  name: "",
  botanicalName: "",
  rotationBreakYears: 3,
  color: "#8bc34a",
};

const FamilyFormModal: React.FC<FamilyFormModalProps> = ({
  show,
  family,
  api,
  onClose,
  onSaved,
  onError,
}) => {
  const [form, setForm] = useState<PlantFamilyRequest>(EMPTY_FAMILY);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (show) setForm(family ? { ...family } : EMPTY_FAMILY);
  }, [show, family]);

  function save(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    const request = family?.id
      ? api.farmingApiPlantFamiliesUpdate({
          id: family.id,
          plantFamilyRequest: form,
        })
      : api.farmingApiPlantFamiliesCreate({ plantFamilyRequest: form });
    request
      .then(() => {
        onSaved();
        onClose();
      })
      .catch((error) =>
        onError(error, "Pflanzenfamilie konnte nicht gespeichert werden"),
      )
      .finally(() => setSaving(false));
  }

  return (
    <Modal show={show} onHide={onClose}>
      <Form onSubmit={save}>
        <Modal.Header closeButton>
          <Modal.Title>
            {family ? "Pflanzenfamilie bearbeiten" : "Neue Pflanzenfamilie"}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Row className="g-2">
            <Col xs={12}>
              <Form.Label>Name</Form.Label>
              <Form.Control
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </Col>
            <Col xs={12}>
              <Form.Label>Botanischer Name</Form.Label>
              <Form.Control
                value={form.botanicalName}
                onChange={(e) =>
                  setForm({ ...form, botanicalName: e.target.value })
                }
              />
            </Col>
            <Col xs={8}>
              <Form.Label>Anbaupause (Jahre)</Form.Label>
              <Form.Control
                type="number"
                min={0}
                required
                value={form.rotationBreakYears}
                onChange={(e) =>
                  setForm({
                    ...form,
                    rotationBreakYears: Number(e.target.value),
                  })
                }
              />
            </Col>
            <Col xs={4}>
              <Form.Label>Farbe</Form.Label>
              <Form.Control
                type="color"
                value={form.color}
                onChange={(e) => setForm({ ...form, color: e.target.value })}
              />
            </Col>
          </Row>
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

export default FamilyFormModal;
