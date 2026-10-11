import React, { useEffect, useState } from "react";
import { Col, Form, Modal, Row } from "react-bootstrap";
import {
  Crop,
  FarmingApi,
  FarmingProduct,
  ShareContent,
} from "../../api-client";
import TapirButton from "../../components/TapirButton";
import { fromIsoDate, toIsoDate } from "../utils/dates";
import { HARVEST_UNIT_LABELS } from "../utils/labels";

interface ShareContentModalProps {
  show: boolean;
  shareContent: ShareContent | null;
  products: FarmingProduct[];
  crops: Crop[];
  api: FarmingApi;
  onClose: () => void;
  onSaved: () => void;
  onError: (error: unknown, message: string) => void;
}

interface FormState {
  product: string;
  crop: string;
  validFrom: string;
  validTo: string;
  quantityPerShare: string;
}

function emptyForm(products: FarmingProduct[], crops: Crop[]): FormState {
  const year = new Date().getFullYear();
  return {
    product: products[0]?.id ?? "",
    crop: crops[0]?.id ?? "",
    validFrom: `${year}-01-01`,
    validTo: `${year}-12-31`,
    quantityPerShare: "1",
  };
}

const ShareContentModal: React.FC<ShareContentModalProps> = ({
  show,
  shareContent,
  products,
  crops,
  api,
  onClose,
  onSaved,
  onError,
}) => {
  const [form, setForm] = useState<FormState>(emptyForm(products, crops));
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!show) return;
    setForm(
      shareContent
        ? {
            product: shareContent.product,
            crop: shareContent.crop,
            validFrom: toIsoDate(shareContent.validFrom),
            validTo: toIsoDate(shareContent.validTo),
            quantityPerShare: shareContent.quantityPerShare,
          }
        : emptyForm(products, crops),
    );
  }, [show, shareContent]);

  const selectedCrop = crops.find((crop) => crop.id === form.crop);

  function save(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    const shareContentRequest = {
      product: form.product,
      crop: form.crop,
      validFrom: fromIsoDate(form.validFrom),
      validTo: fromIsoDate(form.validTo),
      quantityPerShare: form.quantityPerShare,
    };
    const request = shareContent?.id
      ? api.farmingApiShareContentsUpdate({
          id: shareContent.id,
          shareContentRequest,
        })
      : api.farmingApiShareContentsCreate({ shareContentRequest });
    request
      .then(() => {
        onSaved();
        onClose();
      })
      .catch((error) =>
        onError(error, "Anteilsinhalt konnte nicht gespeichert werden"),
      )
      .finally(() => setSaving(false));
  }

  return (
    <Modal show={show} onHide={onClose}>
      <Form onSubmit={save}>
        <Modal.Header closeButton>
          <Modal.Title>
            {shareContent ? "Anteilsinhalt bearbeiten" : "Neuer Anteilsinhalt"}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Row className="g-2">
            <Col xs={12}>
              <Form.Label>Produkt (Anteil)</Form.Label>
              <Form.Select
                required
                value={form.product}
                onChange={(e) => setForm({ ...form, product: e.target.value })}
              >
                {products.map((product) => (
                  <option key={product.id} value={product.id}>
                    {product.typeName}: {product.name}
                  </option>
                ))}
              </Form.Select>
            </Col>
            <Col xs={12}>
              <Form.Label>Kultur</Form.Label>
              <Form.Select
                required
                value={form.crop}
                onChange={(e) => setForm({ ...form, crop: e.target.value })}
              >
                {crops.map((crop) => (
                  <option key={crop.id} value={crop.id}>
                    {crop.name}
                  </option>
                ))}
              </Form.Select>
            </Col>
            <Col xs={6}>
              <Form.Label>Gültig ab</Form.Label>
              <Form.Control
                type="date"
                required
                value={form.validFrom}
                onChange={(e) =>
                  setForm({ ...form, validFrom: e.target.value })
                }
              />
            </Col>
            <Col xs={6}>
              <Form.Label>Gültig bis</Form.Label>
              <Form.Control
                type="date"
                required
                min={form.validFrom}
                value={form.validTo}
                onChange={(e) => setForm({ ...form, validTo: e.target.value })}
              />
            </Col>
            <Col xs={12}>
              <Form.Label>
                Menge je Anteil und Lieferung
                {selectedCrop?.harvestUnit &&
                  ` (${HARVEST_UNIT_LABELS[selectedCrop.harvestUnit]})`}
              </Form.Label>
              <Form.Control
                type="number"
                step="0.001"
                min="0"
                required
                value={form.quantityPerShare}
                onChange={(e) =>
                  setForm({ ...form, quantityPerShare: e.target.value })
                }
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

export default ShareContentModal;
