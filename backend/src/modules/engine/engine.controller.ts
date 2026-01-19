import { Request, Response } from 'express';
import fetch from 'node-fetch';

const ENGINE_URL = process.env.ENGINE_URL || 'http://engine:8000';

/**
 * Proxy endpoint for running the DRG engine with streaming logs.
 * Streams SSE events from the engine to the frontend.
 */
export async function handleEngineRun(req: Request, res: Response) {
    const { input_text } = req.body;

    if (!input_text || typeof input_text !== 'string' || !input_text.trim()) {
        return res.status(400).json({ error: 'input_text is required' });
    }

    let aborted = false;

    try {
        // Set up SSE headers
        res.setHeader('Content-Type', 'text/event-stream');
        res.setHeader('Cache-Control', 'no-cache');
        res.setHeader('Connection', 'keep-alive');
        res.setHeader('X-Accel-Buffering', 'no'); // Disable nginx buffering
        res.flushHeaders();

        // Make request to engine
        const engineResponse = await fetch(`${ENGINE_URL}/run`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'text/event-stream',
            },
            body: JSON.stringify({ input_text }),
        });

        if (!engineResponse.ok) {
            const errorText = await engineResponse.text();
            res.write(`event: error\ndata: ${JSON.stringify({ message: errorText })}\n\n`);
            res.end();
            return;
        }

        if (!engineResponse.body) {
            res.write(`event: error\ndata: ${JSON.stringify({ message: 'No response body from engine' })}\n\n`);
            res.end();
            return;
        }

        // Stream the response from engine to client using pipe
        const stream = engineResponse.body;

        // Pipe the stream directly to the response
        stream.pipe(res);

        // Handle stream errors
        stream.on('error', (error: Error) => {
            console.error('Stream error:', error);
            if (!aborted) {
                res.write(`event: error\ndata: ${JSON.stringify({ message: error.message })}\n\n`);
                res.end();
            }
        });

        // Handle client disconnect
        req.on('close', () => {
            aborted = true;
            stream.unpipe(res);
            // node-fetch v2 body is a PassThrough stream which can be destroyed
            if (typeof (stream as any).destroy === 'function') {
                (stream as any).destroy();
            }
        });

    } catch (error) {
        console.error('Engine proxy error:', error);

        // If headers haven't been sent, send JSON error
        if (!res.headersSent) {
            return res.status(500).json({ error: 'Failed to connect to engine' });
        }

        // Otherwise send SSE error
        res.write(`event: error\ndata: ${JSON.stringify({ message: 'Failed to connect to engine' })}\n\n`);
        res.end();
    }
}
