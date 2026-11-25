import { useEffect, useState } from 'react';
import {
  BarChart3,
  CheckCircle2,
  CircleAlert,
  Database,
  LoaderCircle,
  Play,
  Users,
  Package,
} from 'lucide-react';
import { api, formatCurrency, formatDateTime, getErrorMessage } from '../lib/api';

interface ETLRunRecord {
  run_id: string;
  pipeline_name: string;
  status: string;
  rows_processed: number;
  quality_check_passed: boolean;
  quality_notes?: string | null;
  started_at: string;
  completed_at?: string | null;
}

interface DailySalesMart {
  date_key: number;
  sale_date: string;
  total_orders: number;
  total_units_sold: number;
  total_revenue: number;
  total_cost: number;
  total_gross_profit: number;
  avg_order_value: number;
}

interface ProductPerfMart {
  product_id: string;
  sku: string;
  product_name: string;
  category_name?: string | null;
  total_sold_qty: number;
  total_revenue: number;
  total_cost: number;
  total_gross_profit: number;
  gross_margin_pct: number;
}

interface CustomerLTVMart {
  customer_id: string;
  code: string;
  full_name: string;
  tier: string;
  total_orders: number;
  total_spend: number;
  avg_order_value: number;
  last_purchase_date?: string | null;
  rfm_recency_days?: number | null;
}

export function WarehousePage({
  onNotice,
  onError,
}: {
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
}) {
  const [martTab, setMartTab] = useState<'daily' | 'products' | 'customers' | 'etl'>('daily');
  const [dailySales, setDailySales] = useState<DailySalesMart[]>([]);
  const [productPerf, setProductPerf] = useState<ProductPerfMart[]>([]);
  const [customerLtv, setCustomerLtv] = useState<CustomerLTVMart[]>([]);
  const [etlHistory, setEtlHistory] = useState<ETLRunRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [etlBusy, setEtlBusy] = useState(false);

  const loadWarehouse = async () => {
    setLoading(true);
    try {
      const [dailyRes, prodRes, custRes, histRes] = await Promise.all([
        api.get<DailySalesMart[]>('/warehouse/marts/daily-sales'),
        api.get<ProductPerfMart[]>('/warehouse/marts/product-performance'),
        api.get<CustomerLTVMart[]>('/warehouse/marts/customer-ltv'),
        api.get<ETLRunRecord[]>('/warehouse/etl/history'),
      ]);
      setDailySales(dailyRes.data);
      setProductPerf(prodRes.data);
      setCustomerLtv(custRes.data);
      setEtlHistory(histRes.data);
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadWarehouse();
  }, []);

  const handleRunEtl = async () => {
    setEtlBusy(true);
    try {
      const res = await api.post<ETLRunRecord>('/warehouse/etl/run');
      onNotice(
        `ETL hoàn tất (${res.data.status}) · Đã xử lý ${res.data.rows_processed} dòng · Kiểm tra chất lượng: ${res.data.quality_check_passed ? 'ĐẠT' : 'CẢNH BÁO'}`,
      );
      await loadWarehouse();
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setEtlBusy(false);
    }
  };

  return (
    <section className="panel-card data-panel">
      <div className="section-heading data-heading">
        <div>
          <span className="eyebrow">DATA WAREHOUSE &amp; BI MARTS</span>
          <h2>Phân tích kho dữ liệu</h2>
        </div>
        <div className="data-actions" style={{ flexWrap: 'wrap', gap: '8px' }}>
          <button
            className={`button ${martTab === 'daily' ? 'button-primary' : 'button-light'}`}
            type="button"
            onClick={() => setMartTab('daily')}
          >
            <BarChart3 size={15} /> Doanh thu ngày
          </button>
          <button
            className={`button ${martTab === 'products' ? 'button-primary' : 'button-light'}`}
            type="button"
            onClick={() => setMartTab('products')}
          >
            <Package size={15} /> Hiệu quả sản phẩm
          </button>
          <button
            className={`button ${martTab === 'customers' ? 'button-primary' : 'button-light'}`}
            type="button"
            onClick={() => setMartTab('customers')}
          >
            <Users size={15} /> Khách hàng LTV / RFM
          </button>
          <button
            className={`button ${martTab === 'etl' ? 'button-primary' : 'button-light'}`}
            type="button"
            onClick={() => setMartTab('etl')}
          >
            <Database size={15} /> Lịch sử ETL ({etlHistory.length})
          </button>
          <button
            className="button button-primary"
            type="button"
            onClick={() => void handleRunEtl()}
            disabled={etlBusy}
          >
            {etlBusy ? <LoaderCircle className="spin" size={16} /> : <Play size={16} />}
            {etlBusy ? 'Đang đồng bộ...' : 'Chạy đồng bộ ETL'}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="loading-panel">
          <LoaderCircle className="spin" size={24} />
          <span>Đang tải dữ liệu Data Warehouse...</span>
        </div>
      ) : (
        <>
          {martTab === 'daily' && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>NGÀY BÁN</th>
                    <th>SỐ ĐƠN</th>
                    <th>SỐ LƯỢNG BÁN</th>
                    <th>DOANH THU THUẦN</th>
                    <th>GIÁ VỐN</th>
                    <th>LỢI NHUẬN GỘP</th>
                    <th>GIÁ TRỊ TB/ĐƠN</th>
                  </tr>
                </thead>
                <tbody>
                  {dailySales.map((row) => (
                    <tr key={row.date_key}>
                      <td><strong>{row.sale_date}</strong></td>
                      <td>{row.total_orders}</td>
                      <td>{row.total_units_sold}</td>
                      <td className="price-cell">{formatCurrency(row.total_revenue)}</td>
                      <td>{formatCurrency(row.total_cost)}</td>
                      <td style={{ color: '#16a34a', fontWeight: 600 }}>{formatCurrency(row.total_gross_profit)}</td>
                      <td>{formatCurrency(row.avg_order_value)}</td>
                    </tr>
                  ))}
                  {dailySales.length === 0 && (
                    <tr>
                      <td colSpan={7}><div className="empty-state">Chưa có dữ liệu. Nhấn "Chạy đồng bộ ETL" để tổng hợp.</div></td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {martTab === 'products' && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>SẢN PHẨM</th>
                    <th>DANH MỤC</th>
                    <th>ĐÃ BÁN</th>
                    <th>DOANH THU</th>
                    <th>LỢI NHUẬN GỘP</th>
                    <th>BIÊN LN</th>
                  </tr>
                </thead>
                <tbody>
                  {productPerf.map((row) => (
                    <tr key={row.product_id}>
                      <td><strong className="sku-text">{row.sku}</strong></td>
                      <td><strong>{row.product_name}</strong></td>
                      <td>{row.category_name ?? '—'}</td>
                      <td>{row.total_sold_qty}</td>
                      <td className="price-cell">{formatCurrency(row.total_revenue)}</td>
                      <td style={{ color: '#16a34a', fontWeight: 600 }}>{formatCurrency(row.total_gross_profit)}</td>
                      <td><span className="tier-badge">{row.gross_margin_pct.toFixed(1)}%</span></td>
                    </tr>
                  ))}
                  {productPerf.length === 0 && (
                    <tr>
                      <td colSpan={7}><div className="empty-state">Chưa có dữ liệu sản phẩm trong kho phân tích.</div></td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {martTab === 'customers' && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>MÃ KH</th>
                    <th>KHÁCH HÀNG</th>
                    <th>HẠNG</th>
                    <th>SỐ ĐƠN</th>
                    <th>TỔNG CHI TIÊU (LTV)</th>
                    <th>TB / ĐƠN</th>
                    <th>LẦN MUA CUỐI</th>
                    <th>RECENCY (NGÀY)</th>
                  </tr>
                </thead>
                <tbody>
                  {customerLtv.map((row) => (
                    <tr key={row.customer_id}>
                      <td><strong className="sku-text">{row.code}</strong></td>
                      <td><strong>{row.full_name}</strong></td>
                      <td><span className="tier-badge">{row.tier}</span></td>
                      <td>{row.total_orders}</td>
                      <td className="price-cell">{formatCurrency(row.total_spend)}</td>
                      <td>{formatCurrency(row.avg_order_value)}</td>
                      <td>{row.last_purchase_date ?? '—'}</td>
                      <td>{row.rfm_recency_days !== null && row.rfm_recency_days !== undefined ? `${row.rfm_recency_days} ngày` : '—'}</td>
                    </tr>
                  ))}
                  {customerLtv.length === 0 && (
                    <tr>
                      <td colSpan={8}><div className="empty-state">Chưa có dữ liệu khách hàng trong kho phân tích.</div></td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {martTab === 'etl' && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>PIPELINE</th>
                    <th>TRẠNG THÁI</th>
                    <th>SỐ DÒNG</th>
                    <th>ĐỐI SOÁT CHẤT LƯỢNG</th>
                    <th>THỜI GIAN CHẠY</th>
                    <th>GHI CHÚ ĐỐI SOÁT</th>
                  </tr>
                </thead>
                <tbody>
                  {etlHistory.map((run) => (
                    <tr key={run.run_id}>
                      <td><strong>{run.pipeline_name}</strong></td>
                      <td>
                        <span className={run.status === 'SUCCESS' ? 'status-badge status-active' : 'status-badge status-inactive'}>
                          {run.status}
                        </span>
                      </td>
                      <td>{run.rows_processed}</td>
                      <td>
                        {run.quality_check_passed ? (
                          <span style={{ color: '#16a34a', display: 'inline-flex', alignItems: 'center', gap: 4, fontWeight: 600 }}>
                            <CheckCircle2 size={15} /> Đạt chuẩn
                          </span>
                        ) : (
                          <span style={{ color: '#dc2626', display: 'inline-flex', alignItems: 'center', gap: 4, fontWeight: 600 }}>
                            <CircleAlert size={15} /> Lỗi đối soát
                          </span>
                        )}
                      </td>
                      <td>{formatDateTime(run.started_at)}</td>
                      <td style={{ fontSize: '12px', color: '#475569' }}>{run.quality_notes || '—'}</td>
                    </tr>
                  ))}
                  {etlHistory.length === 0 && (
                    <tr>
                      <td colSpan={6}><div className="empty-state">Chưa có lịch sử chạy ETL.</div></td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
