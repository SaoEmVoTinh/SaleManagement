import { useEffect, useState, type FormEvent } from 'react';
import {
  Building2,
  CheckCircle2,
  LoaderCircle,
  PackageCheck,
  Plus,
  Trash2,
  Truck,
  X,
} from 'lucide-react';
import { api, formatCurrency, getErrorMessage } from '../lib/api';

interface Supplier {
  id: string;
  code: string;
  name: string;
  contact_person?: string | null;
  email?: string | null;
  phone?: string | null;
  payment_terms: string;
  is_active: boolean;
}

interface PurchaseOrderItem {
  id: string;
  product_id: string;
  quantity_ordered: number;
  quantity_received: number;
  unit_cost: string | number;
  subtotal: string | number;
  product?: { id: string; sku: string; name: string } | null;
}

interface PurchaseOrder {
  id: string;
  po_number: string;
  supplier_id: string;
  status: string;
  order_date: string;
  expected_date?: string | null;
  received_date?: string | null;
  total_amount: string | number;
  notes?: string | null;
  supplier?: Supplier | null;
  items: PurchaseOrderItem[];
}

interface ProductBrief {
  id: string;
  sku: string;
  name: string;
  cost_price: string | number;
}

interface StorageLocation {
  id: string;
  code: string;
  name: string;
}

const PO_STATUS_LABELS: Record<string, string> = {
  DRAFT: 'Bản nháp',
  SUBMITTED: 'Đã gửi',
  APPROVED: 'Đã duyệt',
  PARTIALLY_RECEIVED: 'Nhận một phần',
  RECEIVED: 'Đã nhập kho',
  CANCELLED: 'Đã hủy',
};

export function PurchasingPage({
  products,
  locations,
  isAdmin = false,
  onNotice,
  onError,
  onDataChanged,
}: {
  products: ProductBrief[];
  locations: StorageLocation[];
  isAdmin?: boolean;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
  onDataChanged: () => void;
}) {
  const [subTab, setSubTab] = useState<'orders' | 'suppliers'>('orders');
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [loading, setLoading] = useState(true);

  // Create Supplier dialog
  const [supDialog, setSupDialog] = useState(false);
  const [supCode, setSupCode] = useState('');
  const [supName, setSupName] = useState('');
  const [supContact, setSupContact] = useState('');
  const [supPhone, setSupPhone] = useState('');
  const [supEmail, setSupEmail] = useState('');
  const [supTerms, setSupTerms] = useState('NET30');
  const [supBusy, setSupBusy] = useState(false);

  // Create PO dialog
  const [poDialog, setPoDialog] = useState(false);
  const [poSupplierId, setPoSupplierId] = useState('');
  const [poProductId, setPoProductId] = useState('');
  const [poQty, setPoQty] = useState(20);
  const [poCost, setPoCost] = useState('100000');
  const [poNotes, setPoNotes] = useState('');
  const [poBusy, setPoBusy] = useState(false);

  // Receive PO dialog
  const [receivePo, setReceivePo] = useState<PurchaseOrder | null>(null);
  const [receiveLocationId, setReceiveLocationId] = useState(locations[0]?.id ?? '');
  const [receiveBusy, setReceiveBusy] = useState(false);

  const loadPurchasing = async () => {
    setLoading(true);
    try {
      const [supRes, poRes] = await Promise.all([
        api.get<{ items: Supplier[] }>('/purchasing/suppliers', { params: { limit: 100 } }),
        api.get<{ items: PurchaseOrder[] }>('/purchasing/orders', { params: { limit: 100 } }),
      ]);
      setSuppliers(supRes.data.items);
      setOrders(poRes.data.items);
      if (!poSupplierId && supRes.data.items.length > 0) setPoSupplierId(supRes.data.items[0].id);
      if (!poProductId && products.length > 0) {
        setPoProductId(products[0].id);
        setPoCost(String(products[0].cost_price));
      }
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadPurchasing();
  }, []);

  useEffect(() => {
    if (!receiveLocationId && locations.length > 0) setReceiveLocationId(locations[0].id);
  }, [locations, receiveLocationId]);

  const handleCreateSupplier = async (e: FormEvent) => {
    e.preventDefault();
    setSupBusy(true);
    try {
      await api.post('/purchasing/suppliers', {
        code: supCode.trim(),
        name: supName.trim(),
        contact_person: supContact.trim() || null,
        phone: supPhone.trim() || null,
        email: supEmail.trim() || null,
        payment_terms: supTerms,
      });
      onNotice(`Đã thêm nhà cung cấp ${supName.trim()}.`);
      setSupDialog(false);
      setSupCode('');
      setSupName('');
      setSupContact('');
      setSupPhone('');
      setSupEmail('');
      await loadPurchasing();
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setSupBusy(false);
    }
  };

  const handleCreatePo = async (e: FormEvent) => {
    e.preventDefault();
    if (!poSupplierId || !poProductId) return;
    setPoBusy(true);
    try {
      const res = await api.post<PurchaseOrder>('/purchasing/orders', {
        supplier_id: poSupplierId,
        notes: poNotes.trim() || null,
        items: [
          {
            product_id: poProductId,
            quantity_ordered: Number(poQty),
            unit_cost: poCost,
          },
        ],
      });
      onNotice(`Đã tạo đơn nhập hàng ${res.data.po_number}.`);
      setPoDialog(false);
      setPoNotes('');
      await loadPurchasing();
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setPoBusy(false);
    }
  };

  const handleReceivePo = async (e: FormEvent) => {
    e.preventDefault();
    if (!receivePo || !receiveLocationId) return;
    const pendingItems = receivePo.items
      .filter((item) => item.quantity_ordered - item.quantity_received > 0)
      .map((item) => ({
        product_id: item.product_id,
        quantity_received: item.quantity_ordered - item.quantity_received,
      }));

    if (pendingItems.length === 0) {
      onError('Đơn hàng này đã nhận đủ số lượng.');
      return;
    }

    setReceiveBusy(true);
    try {
      const res = await api.post<PurchaseOrder>(`/purchasing/orders/${receivePo.id}/receive`, {
        location_id: receiveLocationId,
        received_items: pendingItems,
      });
      onNotice(`Đã nhập kho thành công đơn ${res.data.po_number}. Tồn kho đã được cộng tự động.`);
      setReceivePo(null);
      await loadPurchasing();
      onDataChanged();
    } catch (err) {
      onError(getErrorMessage(err));
    } finally {
      setReceiveBusy(false);
    }
  };

  return (
    <section className="panel-card data-panel">
      <div className="section-heading data-heading">
        <div>
          <span className="eyebrow">NHẬP HÀNG & NHÀ CUNG CẤP</span>
          <h2>Quản lý mua hàng (PO)</h2>
        </div>
        <div className="data-actions" style={{ gap: '8px' }}>
          <button
            className={`button ${subTab === 'orders' ? 'button-primary' : 'button-light'}`}
            type="button"
            onClick={() => setSubTab('orders')}
          >
            <Truck size={16} /> Đơn nhập hàng ({orders.length})
          </button>
          <button
            className={`button ${subTab === 'suppliers' ? 'button-primary' : 'button-light'}`}
            type="button"
            onClick={() => setSubTab('suppliers')}
          >
            <Building2 size={16} /> Nhà cung cấp ({suppliers.length})
          </button>
          {subTab === 'orders' ? (
            <button
              className="button button-primary"
              type="button"
              onClick={() => setPoDialog(true)}
              disabled={suppliers.length === 0 || products.length === 0}
            >
              <Plus size={16} /> Tạo đơn nhập (PO)
            </button>
          ) : (
            <button className="button button-primary" type="button" onClick={() => setSupDialog(true)}>
              <Plus size={16} /> Thêm nhà cung cấp
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="loading-panel">
          <LoaderCircle className="spin" size={24} />
          <span>Đang tải dữ liệu mua hàng...</span>
        </div>
      ) : subTab === 'orders' ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>MÃ ĐƠN (PO)</th>
                <th>NHÀ CUNG CẤP</th>
                <th>NGÀY ĐẶT</th>
                <th>SỐ MẶT HÀNG</th>
                <th>TỔNG TIỀN</th>
                <th>TRẠNG THÁI</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {orders.map((po) => (
                <tr key={po.id}>
                  <td>
                    <strong className="sku-text">{po.po_number}</strong>
                    {po.notes && <small className="table-subtext">{po.notes}</small>}
                  </td>
                  <td>{po.supplier?.name ?? '—'}</td>
                  <td>{po.order_date}</td>
                  <td>{po.items.length} mặt hàng</td>
                  <td className="price-cell">{formatCurrency(po.total_amount)}</td>
                  <td>
                    <span
                      className={
                        po.status === 'RECEIVED'
                          ? 'status-badge status-active'
                          : 'status-badge status-inactive'
                      }
                    >
                      {PO_STATUS_LABELS[po.status] ?? po.status}
                    </span>
                  </td>
                  <td>
                    <div className="row-actions">
                      {po.status !== 'RECEIVED' && po.status !== 'CANCELLED' && (
                        <button
                          className="button button-light stock-view-button"
                          type="button"
                          onClick={() => setReceivePo(po)}
                        >
                          <PackageCheck size={15} /> Nhập kho
                        </button>
                      )}
                      {isAdmin && (
                        <button
                          className="icon-button danger-action"
                          type="button"
                          onClick={async () => {
                            if (!window.confirm(`Xóa đơn nhập "${po.po_number}"?`)) return;
                            try {
                              await api.delete(`/purchasing/orders/${po.id}`);
                              setOrders((current) => current.filter((item) => item.id !== po.id));
                              onNotice(`Đã xóa đơn nhập ${po.po_number}.`);
                              onDataChanged();
                            } catch (err) {
                              onError(getErrorMessage(err));
                            }
                          }}
                          aria-label={`Xóa ${po.po_number}`}
                          title="Xóa đơn nhập"
                        >
                          <Trash2 size={16} />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {orders.length === 0 && (
                <tr>
                  <td colSpan={7}>
                    <div className="empty-state">Chưa có đơn nhập hàng nào.</div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>MÃ NCC</th>
                <th>TÊN NHÀ CUNG CẤP</th>
                <th>LIÊN HỆ</th>
                <th>SỐ ĐIỆN THOẠI</th>
                <th>EMAIL</th>
                <th>ĐIỀU KHOẢN</th>
                {isAdmin && <th />}
              </tr>
            </thead>
            <tbody>
              {suppliers.map((sup) => (
                <tr key={sup.id}>
                  <td><strong className="sku-text">{sup.code}</strong></td>
                  <td><strong>{sup.name}</strong></td>
                  <td>{sup.contact_person || '—'}</td>
                  <td>{sup.phone || '—'}</td>
                  <td>{sup.email || '—'}</td>
                  <td><span className="tier-badge">{sup.payment_terms}</span></td>
                  {isAdmin && (
                    <td>
                      <button
                        className="icon-button danger-action"
                        type="button"
                        onClick={async () => {
                          if (!window.confirm(`Xóa nhà cung cấp "${sup.name}" (${sup.code})?`)) return;
                          try {
                            await api.delete(`/purchasing/suppliers/${sup.id}`);
                            setSuppliers((current) => current.filter((item) => item.id !== sup.id));
                            onNotice(`Đã xóa nhà cung cấp ${sup.name}.`);
                            onDataChanged();
                          } catch (err) {
                            onError(getErrorMessage(err));
                          }
                        }}
                        aria-label={`Xóa ${sup.name}`}
                        title="Xóa nhà cung cấp"
                      >
                        <Trash2 size={16} />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
              {suppliers.length === 0 && (
                <tr>
                  <td colSpan={isAdmin ? 7 : 6}>
                    <div className="empty-state">Chưa có nhà cung cấp nào.</div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {supDialog && (
        <div className="modal-backdrop" role="presentation" onClick={() => setSupDialog(false)}>
          <form className="modal-card" onSubmit={(e) => void handleCreateSupplier(e)} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div><span className="eyebrow">NHÀ CUNG CẤP</span><h2>Thêm nhà cung cấp mới</h2></div>
              <button className="icon-button" type="button" onClick={() => setSupDialog(false)}><X size={18} /></button>
            </div>
            <div className="form-grid">
              <label>Mã NCC *<input required minLength={2} placeholder="SUP-001" value={supCode} onChange={(e) => setSupCode(e.target.value)} /></label>
              <label>Điều khoản TT<select value={supTerms} onChange={(e) => setSupTerms(e.target.value)}><option value="NET30">NET30</option><option value="NET15">NET15</option><option value="COD">COD</option></select></label>
              <label className="span-2">Tên nhà cung cấp *<input required minLength={2} value={supName} onChange={(e) => setSupName(e.target.value)} /></label>
              <label>Người liên hệ<input value={supContact} onChange={(e) => setSupContact(e.target.value)} /></label>
              <label>Số điện thoại<input value={supPhone} onChange={(e) => setSupPhone(e.target.value)} /></label>
              <label className="span-2">Email<input type="email" value={supEmail} onChange={(e) => setSupEmail(e.target.value)} /></label>
            </div>
            <div className="modal-actions">
              <button className="button button-quiet" type="button" onClick={() => setSupDialog(false)}>Hủy</button>
              <button className="button button-primary" type="submit" disabled={supBusy}>
                {supBusy && <LoaderCircle className="spin" size={16} />} Lưu nhà cung cấp
              </button>
            </div>
          </form>
        </div>
      )}

      {poDialog && (
        <div className="modal-backdrop" role="presentation" onClick={() => setPoDialog(false)}>
          <form className="modal-card" onSubmit={(e) => void handleCreatePo(e)} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div><span className="eyebrow">MUA HÀNG</span><h2>Tạo đơn đặt hàng (PO)</h2></div>
              <button className="icon-button" type="button" onClick={() => setPoDialog(false)}><X size={18} /></button>
            </div>
            <div className="form-grid">
              <label className="span-2">
                Nhà cung cấp *
                <select value={poSupplierId} onChange={(e) => setPoSupplierId(e.target.value)} required>
                  {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.code})</option>)}
                </select>
              </label>
              <label className="span-2">
                Sản phẩm nhập *
                <select
                  value={poProductId}
                  onChange={(e) => {
                    setPoProductId(e.target.value);
                    const p = products.find((item) => item.id === e.target.value);
                    if (p) setPoCost(String(p.cost_price));
                  }}
                  required
                >
                  {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
                </select>
              </label>
              <label>Số lượng đặt *<input type="number" min={1} required value={poQty} onChange={(e) => setPoQty(Number(e.target.value))} /></label>
              <label>Đơn giá nhập (₫) *<input type="number" min={0} required value={poCost} onChange={(e) => setPoCost(e.target.value)} /></label>
              <label className="span-2">Ghi chú<input value={poNotes} onChange={(e) => setPoNotes(e.target.value)} placeholder="Nhập bổ sung kỳ mới..." /></label>
            </div>
            <div className="modal-actions">
              <button className="button button-quiet" type="button" onClick={() => setPoDialog(false)}>Hủy</button>
              <button className="button button-primary" type="submit" disabled={poBusy}>
                {poBusy && <LoaderCircle className="spin" size={16} />} Tạo đơn PO
              </button>
            </div>
          </form>
        </div>
      )}

      {receivePo && (
        <div className="modal-backdrop" role="presentation" onClick={() => setReceivePo(null)}>
          <form className="modal-card" onSubmit={(e) => void handleReceivePo(e)} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div><span className="eyebrow">NHẬP KHO</span><h2>Xác nhận nhận hàng {receivePo.po_number}</h2></div>
              <button className="icon-button" type="button" onClick={() => setReceivePo(null)}><X size={18} /></button>
            </div>
            <div className="form-grid">
              <label className="span-2">
                Kho nhận hàng *
                <select value={receiveLocationId} onChange={(e) => setReceiveLocationId(e.target.value)} required>
                  {locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name} ({loc.code})</option>)}
                </select>
              </label>
            </div>
            <div style={{ marginTop: '12px', fontSize: '13px', color: '#475569' }}>
              Các sản phẩm sẽ được cộng tồn kho tự động:
              <ul style={{ marginTop: '6px', paddingLeft: '18px' }}>
                {receivePo.items.map((item) => (
                  <li key={item.id}>
                    <strong>{item.product?.name ?? item.product_id.slice(0, 8)}</strong>: nhận{' '}
                    {item.quantity_ordered - item.quantity_received} đơn vị
                  </li>
                ))}
              </ul>
            </div>
            <div className="modal-actions">
              <button className="button button-quiet" type="button" onClick={() => setReceivePo(null)}>Hủy</button>
              <button className="button button-primary" type="submit" disabled={receiveBusy}>
                {receiveBusy ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />} Xác nhận nhập kho
              </button>
            </div>
          </form>
        </div>
      )}
    </section>
  );
}
