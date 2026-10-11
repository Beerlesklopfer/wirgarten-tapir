import React from "react";
import { Card, Col, Row } from "react-bootstrap";
import type { FarmingPageProps } from "../mountFarmingPage";

const CockpitPage: React.FC<FarmingPageProps> = () => {
  return (
    <Row className="mt-4 g-3">
      <Col xs={12}>
        <h2>Anbau-Cockpit</h2>
      </Col>
      <Col lg={8}>
        <Card>
          <Card.Header>Feldübersicht</Card.Header>
          <Card.Body className="text-muted">
            Hier erscheint die Feldübersicht aus dem Hearth-Screen.
          </Card.Body>
        </Card>
      </Col>
      <Col lg={4}>
        <Card>
          <Card.Header>Aufgaben dieser Woche</Card.Header>
          <Card.Body className="text-muted">Noch keine Aufgaben.</Card.Body>
        </Card>
      </Col>
    </Row>
  );
};

export default CockpitPage;
