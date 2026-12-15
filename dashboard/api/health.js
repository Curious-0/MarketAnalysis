export default function handler(req, res) {
    res.status(200).json({
        status: "ok",
        service: "market-basket-dashboard",
        timestamp: new Date().toISOString(),
    });
}