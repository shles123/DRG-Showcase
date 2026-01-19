import { NextRequest } from 'next/server';

const BACKEND_URL = process.env.BACKEND_URL || 'http://backend:5001';

export async function POST(request: NextRequest) {
    try {
        const body = await request.json();
        const { input_text } = body;

        if (!input_text || typeof input_text !== 'string' || !input_text.trim()) {
            return new Response(
                JSON.stringify({ error: 'input_text is required' }),
                { status: 400, headers: { 'Content-Type': 'application/json' } }
            );
        }

        // Forward request to backend
        const backendResponse = await fetch(`${BACKEND_URL}/api/engine/run`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'text/event-stream',
            },
            body: JSON.stringify({ input_text }),
        });

        if (!backendResponse.ok) {
            const errorText = await backendResponse.text();
            return new Response(
                JSON.stringify({ error: errorText }),
                { status: backendResponse.status, headers: { 'Content-Type': 'application/json' } }
            );
        }

        // Stream the response
        return new Response(backendResponse.body, {
            headers: {
                'Content-Type': 'text/event-stream',
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
            },
        });

    } catch (error) {
        console.error('Engine API error:', error);
        return new Response(
            JSON.stringify({ error: 'Failed to connect to engine service' }),
            { status: 500, headers: { 'Content-Type': 'application/json' } }
        );
    }
}
