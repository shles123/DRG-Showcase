import express from 'express';
import dotenv from 'dotenv';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import { handleContactForm } from './modules/contact/contact.controller';
import { handleTelemetryRun } from './modules/telemetry/telemetry.controller';
import { handleLogin } from './modules/login/login.controller';
import { handleEngineRun } from './modules/engine/engine.controller';

dotenv.config();

const app = express();
const port = process.env.PORT || 5001;

// Middleware
app.use(helmet());
app.use(cors());
app.use(morgan('dev'));
app.use(express.json({ limit: '50mb' })); // Increase payload limit for large traces

// Routes
app.post('/api/contact', handleContactForm);
app.post('/api/telemetry/run', handleTelemetryRun);
app.post('/api/auth/login', handleLogin);
app.post('/api/engine/run', handleEngineRun);

// Health check
app.get('/health', (req, res) => {
    res.json({ status: 'ok' });
});

app.listen(port, () => {
    console.log(`Backend server running on port ${port}`);
});
