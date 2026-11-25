import { useEffect, useMemo, useState, type FormEvent } from 'react';
import {
  Download,
  Eye,
  LoaderCircle,
  ReceiptText,
  RotateCcw,
  Search,
  Trash2,
  UserRound,
  X,
} from 'lucide-react';
import { api, formatCurrency, formatDateTime, getErrorMessage } from '../lib/api';

interface ProductBrief {
  id: string;
  sku: string;
  name: string;
  unit_of_measure: string;
}

interface CustomerBrief {
  id: string;
  code: string;
  full_name: string;
  phone?: string | null;
  tier: string;
}

interface CashierBrief {
  id: string;
  username: string;
  full_name: string;
}

interface LocationBrief {
  id: string;
  code: string;
  name: string;
}

interface SalesOrderItem {
  id: string;
  product_id: string;
  quantity: number;
  unit_price: string | number;
  unit_cost: string | number;
  discount_pct: string | number;
  tax_rate: string | number;
  subtotal: string | number;
  product?: ProductBrief | null;
}

interface SalesOrder {
  id: string;
  order_number: string;
  customer_id?: string | null;
  cashier_id: string;
  location_id?: string | null;
  customer?: CustomerBrief | null;
  cashier?: CashierBrief | null;
  location?: LocationBrief | null;
  status: string;
  subtotal: string | number;
  discount_amount: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  payment_method: string;
  payment_reference?: string | null;
  notes?: string | null;
  created_at: string;
  items: SalesOrderItem[];
}

interface StorageLocation {
  id: string;
  code: string;
  name: string;
}

const PAYMENT_LABELS: Record<string, string> = {
  CASH: 'Tiền mặt',
  CREDIT_CARD: 'Thẻ tín dụng',
  DEBIT_CARD: 'Thẻ ghi nợ',
  BANK_TRANSFER: 'Chuyển khoản',
  LOYALTY_POINTS: 'Điểm thưởng',
  MIXED: 'Kết hợp',
};

const STATUS_LABELS: Record<string, string> = {
  COMPLETED: 'Hoàn tất',
  PENDING: 'Đang chờ',
  VOIDED: 'Đã hủy',
  REFUNDED: 'Đã hoàn tiền',
};

export function OrdersPage({
  locations,
  isAdmin = false,
  onNotice,
  onError,
  onDataChanged,
}: {
  locations: StorageLocation[];
  isAdmin?: boolean;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  onDataChanged: () => void;
}) {
  const [orders, setOrders] = useState<SalesOrder[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [loading, setLoading] = useState(true);
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [paymentFilter, setPaymentFilter] = useState('ALL');

  const [selectedOrder, setSelectedOrder] = useState<SalesOrder | null>(null);
  const [returnOpen, setReturnOpen] = useState(false);
  const [returnReason, setReturnReason] = useState('');
  const [returnLocationId, setReturnLocationId] = useState(locations[0]?.id ?? '');
  const [returnQtys, setReturnQtys] = useState<Record<string, number>>({});
  const [returnRestocked, setReturnRestocked] = useState(true);
  const [returnBusy, setReturnBusy] = useState(false);

  const loadOrders = async (currentSkip: number, query: string) => {
    setLoading(true);
    try {
      const res = await api.get<{ items: SalesOrder[]; total: number }>('/sales/orders', {
        params: {
          skip: currentSkip,
          limit: 50,
          search: query.trim() || undefined,
        },
      });
      setOrders(res.data.items);
      setTotal(res.data.total);
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadOrders(skip, search);
  }, [skip, search]);

  useEffect(() => {
    if (!returnLocationId && locations.length > 0) {
      setReturnLocationId(locations[0].id);
    }
  }, [locations, returnLocationId]);

  const filteredOrders = useMemo(() => {
    return orders.filter((o) => {
      if (statusFilter !== 'ALL' && o.status !== statusFilter) return false;
      if (paymentFilter !== 'ALL' && o.payment_method !== paymentFilter) return false;
      return true;
    });
  }, [orders, statusFilter, paymentFilter]);

  const openOrderDetail = async (order: SalesOrder) => {
    setSelectedOrder(order);
    setReturnOpen(false);
    setReturnReason('');
    const initQtys: Record<string, number> = {};
    order.items.forEach((item) => {
      initQtys[item.product_id] = 0;
    });
    setReturnQtys(initQtys);
    try {
      const res = await api.get<SalesOrder>(`/sales/orders/${order.id}`);
      setSelectedOrder(res.data);
    } catch (err) {
      onError(getErrorMessage(err));
    }
  };

  const handleReturnSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedOrder) return;
    const itemsToReturn = Object.entries(returnQtys)
      .filter(([, qty]) => qty > 0)
      .map(([product_id, quantity]) => ({
        product_id,
        quantity,
        restocked: returnRestocked,
      }));

    if (itemsToReturn.length === 0) {
      onError('Chọn ít nhất 1 sản phẩm với số lượng trả > 0.');
      return;
    }

    setReturnBusy(true);
    try {
      const res = await api.post<{ return_number: string; total_refund: string | number }>(
        '/sales/returns',
        {
          original_order_id: selectedOrder.id,
          reason: returnReason.trim(),
          items: itemsToReturn,
        },
        {
          params: returnRestocked && returnLocationId ? { restock_location_id: returnLocationId } : {},
        },
      );
      onNotice(
        `Đã lập phiếu trả hàng ${res.data.return_number} · Hoàn tiền ${formatCurrency(res.data.total_refund)}`,
      );
      setSelectedOrder(null);
      setReturnOpen(false);
      await loadOrders(skip, search);
      onDataChanged();
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setReturnBusy(false);
    }
  };

  const handleExportCsv = async () => {
    try {
      const res = await api.get<Blob>('/analytics/export/sales-csv', {
        responseType: 'blob',
      });
      const url = URL.createObjectURL(res.data);
      const link = document.createElement('a');
      link.href = url;
      link.download = `sales_export_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      onNotice('Đã xuất file CSV danh sách hóa đơn.');
    } catch (err) {
      onError(getErrorMessage(err));
    }
  };

  return (
    <section className="panel-card data-panel">
      <div className="section-heading data-heading">
        <div>
          <span className="eyebrow">QUẢN LÝ BÁN HÀNG</span>
          <h2>
            Tra cứu hóa đơn <span className="count-badge">{total}</span>
          </h2>
        </div>
        <div className="data-actions" style={{ flexWrap: 'wrap', gap: '8px' }}>
          <form
            style={{ display: 'flex', gap: '8px', alignItems: 'center' }}
            onSubmit={(e) => {
              e.preventDefault();
              setSkip(0);
              setSearch(searchInput.trim());
            }}
          >
            <label className="search-field">
              <Search size={17} />
              <input
                placeholder="Tìm mã hóa đơn, tên/SĐT/mã KH..."
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
              />
            </label>
            <button className="button button-primary" type="submit">
              Tìm
            </button>
            {search && (
              <button
                className="button button-quiet"
                type="button"
                onClick={() => {
                  setSearchInput('');
                  setSearch('');
                  setSkip(0);
                }}
              >
                Xóa
              </button>
            )}
          </form>
          <select
            className="location-select"
            style={{ padding: '8px 12px', borderRadius: '10px', border: '1px solid var(--border, #e2e8f0)' }}
            value={paymentFilter}
            onChange={(e) => setPaymentFilter(e.target.value)}
            aria-label="Lọc phương thức thanh toán"
          >
            <option value="ALL">Mọi thanh toán</option>
            <option value="CASH">Tiền mặt</option>
            <option value="CREDIT_CARD">Thẻ tín dụng</option>
            <option value="DEBIT_CARD">Thẻ ghi nợ</option>
            <option value="BANK_TRANSFER">Chuyển khoản</option>
          </select>
          <select
            className="location-select"
            style={{ padding: '8px 12px', borderRadius: '10px', border: '1px solid var(--border, #e2e8f0)' }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Lọc trạng thái hóa đơn"
          >
            <option value="ALL">Mọi trạng thái</option>
            <option value="COMPLETED">Hoàn tất</option>
            <option value="REFUNDED">Đã hoàn tiền</option>
            <option value="VOIDED">Đã hủy</option>
          </select>
          <button className="button button-light" type="button" onClick={() => void handleExportCsv()}>
            <Download size={16} /> Xuất CSV
          </button>
        </div>
      </div>

      {loading ? (
        <div className="loading-panel">
          <LoaderCircle className="spin" size={24} />
          <span>Đang tải danh sách hóa đơn...</span>
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>MÃ HÓA ĐƠN</th>
                <th>KHÁCH HÀNG</th>
                <th>THU NGÂN / KHO</th>
                <th>THỜI GIAN</th>
                <th>THANH TOÁN</th>
                <th>SỐ MÓN</th>
                <th>TỔNG CỘNG</th>
                <th>TRẠNG THÁI</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {filteredOrders.map((order) => {
                const totalUnits = order.items.reduce((sum, item) => sum + item.quantity, 0);
                return (
                  <tr key={order.id}>
                    <td>
                      <strong className="sku-text">{order.order_number}</strong>
                      {order.notes && <small className="table-subtext">{order.notes}</small>}
                    </td>
                    <td>
                      {order.customer ? (
                        <div>
                          <strong>{order.customer.full_name}</strong>
                          <small className="table-subtext">
                            {order.customer.code} · {order.customer.phone || order.customer.tier}
                          </small>
                        </div>
                      ) : (
                        <span style={{ color: '#64748b' }}>Khách lẻ</span>
                      )}
                    </td>
                    <td>
                      <div>
                        <strong>{order.cashier?.full_name ?? '—'}</strong>
                        <small className="table-subtext">{order.location?.name ?? 'Chưa gắn kho'}</small>
                      </div>
                    </td>
                    <td>{formatDateTime(order.created_at)}</td>
                    <td>
                      <span>{PAYMENT_LABELS[order.payment_method] ?? order.payment_method}</span>
                      {order.payment_reference && (
                        <small className="table-subtext">Ref: {order.payment_reference}</small>
                      )}
                    </td>
                    <td>{totalUnits} sp ({order.items.length} dòng)</td>
                    <td className="price-cell">{formatCurrency(order.total_amount)}</td>
                    <td>
                      <span
                        className={
                          order.status === 'COMPLETED'
                            ? 'status-badge status-active'
                            : 'status-badge status-inactive'
                        }
                      >
                        {STATUS_LABELS[order.status] ?? order.status}
                      </span>
                    </td>
                    <td>
                      <div className="row-actions">
                        <button
                          className="button button-light stock-view-button"
                          type="button"
                          onClick={() => void openOrderDetail(order)}
                        >
                          <Eye size={15} /> Chi tiết
                        </button>
                        {isAdmin && (
                          <button
                            className="icon-button danger-action"
                            type="button"
                            onClick={async () => {
                              if (!window.confirm(`Xóa hóa đơn "${order.order_number}"?`)) return;
                              try {
                                await api.delete(`/sales/orders/${order.id}`);
                                setOrders((current) => current.filter((item) => item.id !== order.id));
                                setTotal((current) => Math.max(0, current - 1));
                                onNotice(`Đã xóa hóa đơn ${order.order_number}.`);
                                onDataChanged();
                              } catch (err) {
                                onError(getErrorMessage(err));
                              }
                            }}
                            aria-label={`Xóa ${order.order_number}`}
                            title="Xóa hóa đơn"
                          >
                            <Trash2 size={16} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
              {filteredOrders.length === 0 && (
                <tr>
                  <td colSpan={9}>
                    <div className="empty-state">Không tìm thấy hóa đơn phù hợp.</div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <div className="customer-pagination">
        <span>
          Hiển thị {total === 0 ? 0 : skip + 1}–{Math.min(skip + orders.length, total)} / {total}
        </span>
        <div>
          <button
            className="button button-light"
            type="button"
            disabled={skip === 0}
            onClick={() => setSkip((s) => Math.max(0, s - 50))}
          >
            Trước
          </button>
          <button
            className="button button-light"
            type="button"
            disabled={skip + orders.length >= total}
            onClick={() => setSkip((s) => s + 50)}
          >
            Tiếp
          </button>
        </div>
      </div>

      {selectedOrder && (
        <div className="modal-backdrop" role="presentation" onClick={() => setSelectedOrder(null)}>
          <div
            className="modal-card"
            role="dialog"
            aria-modal="true"
            style={{ maxWidth: '760px', width: '95%' }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <div>
                <span className="eyebrow">CHI TIẾT HÓA ĐƠN</span>
                <h2>
                  <ReceiptText size={18} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                  {selectedOrder.order_number}
                </h2>
              </div>
              <button className="icon-button" onClick={() => setSelectedOrder(null)} aria-label="Đóng">
                <X size={18} />
              </button>
            </div>

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '12px',
                marginBottom: '16px',
                padding: '12px',
                background: '#f8fafc',
                borderRadius: '10px',
                border: '1px solid #e2e8f0',
                fontSize: '13px',
              }}
            >
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>
                  <UserRound size={13} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                  Khách hàng
                </span>
                {selectedOrder.customer ? (
                  <>
                    <strong>{selectedOrder.customer.full_name}</strong>
                    <div style={{ color: '#475569' }}>
                      {selectedOrder.customer.code} · {selectedOrder.customer.phone || 'Chưa có SĐT'} ·{' '}
                      <span className="tier-badge">{selectedOrder.customer.tier}</span>
                    </div>
                  </>
                ) : (
                  <strong>Khách lẻ (Không lưu hồ sơ)</strong>
                )}
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Thu ngân &amp; Kho xuất</span>
                <strong>{selectedOrder.cashier?.full_name ?? '—'}</strong>
                <div style={{ color: '#475569' }}>
                  {selectedOrder.location?.name ?? 'Chưa ghi nhận kho'}
                </div>
              </div>
              <div>
                <span style={{ color: '#64748b', display: 'block' }}>Thời gian &amp; Thanh toán</span>
                <strong>{formatDateTime(selectedOrder.created_at)}</strong>
                <div style={{ color: '#475569' }}>
                  {PAYMENT_LABELS[selectedOrder.payment_method] ?? selectedOrder.payment_method} ·{' '}
                  {STATUS_LABELS[selectedOrder.status] ?? selectedOrder.status}
                </div>
              </div>
              {selectedOrder.notes && (
                <div style={{ gridColumn: '1 / -1', color: '#475569' }}>
                  <strong>Ghi chú:</strong> {selectedOrder.notes}
                </div>
              )}
            </div>

            <div className="table-wrap" style={{ maxHeight: '260px', overflowY: 'auto' }}>
              <table>
                <thead>
                  <tr>
                    <th>SẢN PHẨM</th>
                    <th>SL</th>
                    <th>ĐƠN GIÁ</th>
                    <th>GIÁ VỐN</th>
                    <th>CHIẾT KHẤU</th>
                    <th>VAT</th>
                    <th>THÀNH TIỀN</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedOrder.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.product?.name ?? item.product_id.slice(0, 8)}</strong>
                        {item.product?.sku && <small className="table-subtext">{item.product.sku}</small>}
                      </td>
                      <td>{item.quantity}</td>
                      <td>{formatCurrency(item.unit_price)}</td>
                      <td style={{ color: '#64748b' }}>{formatCurrency(item.unit_cost)}</td>
                      <td>{(Number(item.discount_pct) * 100).toFixed(0)}%</td>
                      <td>{(Number(item.tax_rate) * 100).toFixed(0)}%</td>
                      <td className="price-cell">{formatCurrency(item.subtotal)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '14px', paddingTop: '12px', borderTop: '1px dashed #cbd5e1' }}>
              <div style={{ fontSize: '13px', color: '#475569' }}>
                Tạm tính: <strong>{formatCurrency(selectedOrder.subtotal)}</strong> · Giảm giá:{' '}
                <strong>{formatCurrency(selectedOrder.discount_amount)}</strong> · VAT:{' '}
                <strong>{formatCurrency(selectedOrder.tax_amount)}</strong>
              </div>
              <div style={{ fontSize: '17px', fontWeight: 700, color: '#2563eb' }}>
                Tổng: {formatCurrency(selectedOrder.total_amount)}
              </div>
            </div>

            {selectedOrder.status === 'COMPLETED' && !returnOpen && (
              <div className="modal-actions" style={{ marginTop: '16px' }}>
                <button
                  className="button button-light"
                  type="button"
                  onClick={() => setReturnOpen(true)}
                >
                  <RotateCcw size={16} /> Trả hàng / Hoàn tiền
                </button>
                <button className="button button-primary" type="button" onClick={() => setSelectedOrder(null)}>
                  Đóng
                </button>
              </div>
            )}

            {returnOpen && (
              <form
                onSubmit={(e) => void handleReturnSubmit(e)}
                style={{ marginTop: '16px', padding: '14px', background: '#f8fafc', borderRadius: '10px', border: '1px solid #e2e8f0' }}
              >
                <strong style={{ display: 'block', marginBottom: '10px' }}>Lập phiếu trả hàng</strong>
                <div style={{ display: 'grid', gap: '8px', marginBottom: '10px' }}>
                  {selectedOrder.items.map((item) => (
                    <label
                      key={item.id}
                      style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '13px' }}
                    >
                      <span>
                        {item.product?.name ?? item.product_id.slice(0, 8)} (tối đa {item.quantity})
                      </span>
                      <input
                        type="number"
                        min={0}
                        max={item.quantity}
                        value={returnQtys[item.product_id] ?? 0}
                        onChange={(e) =>
                          setReturnQtys((prev) => ({
                            ...prev,
                            [item.product_id]: Math.min(item.quantity, Math.max(0, Number(e.target.value))),
                          }))
                        }
                        style={{ width: '80px', padding: '6px', borderRadius: '6px', border: '1px solid #cbd5e1' }}
                      />
                    </label>
                  ))}
                </div>
                <div className="form-grid">
                  <label className="span-2">
                    Lý do trả hàng *
                    <input
                      required
                      minLength={3}
                      placeholder="Khách đổi ý, hàng lỗi..."
                      value={returnReason}
                      onChange={(e) => setReturnReason(e.target.value)}
                    />
                  </label>
                  <label>
                    Hoàn về kho
                    <select
                      value={returnLocationId}
                      onChange={(e) => setReturnLocationId(e.target.value)}
                      disabled={!returnRestocked}
                    >
                      {locations.map((loc) => (
                        <option key={loc.id} value={loc.id}>
                          {loc.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', flexDirection: 'row', marginTop: '20px' }}>
                    <input
                      type="checkbox"
                      checked={returnRestocked}
                      onChange={(e) => setReturnRestocked(e.target.checked)}
                    />
                    Cộng lại tồn kho
                  </label>
                </div>
                <div className="modal-actions" style={{ marginTop: '12px' }}>
                  <button className="button button-quiet" type="button" onClick={() => setReturnOpen(false)}>
                    Hủy
                  </button>
                  <button className="button button-primary" type="submit" disabled={returnBusy}>
                    {returnBusy && <LoaderCircle className="spin" size={16} />} Xác nhận hoàn tiền
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
