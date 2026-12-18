import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { AppState, FlatList, Modal, Pressable, RefreshControl, StyleSheet, Text, View } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { errorText } from "@/lib/theme/sharedStyles";
import { getNotifications, markAllNotificationsRead, markNotificationRead } from "@/lib/api/client";
import type { Notification } from "@/lib/api/types";
import { colors as c } from "@/lib/theme/tokens";

interface Inbox {
  notifications: Notification[]; unread: number; error: string | null; refreshing: boolean;
  refresh: () => Promise<void>; markRead: (id?: string) => Promise<void>;
}
const InboxContext = createContext<Inbox | null>(null);
export function NotificationInboxProvider({ children }: { children: ReactNode }) {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unread, setUnread] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const pending = useRef(false);
  const refresh = useCallback(async () => {
    if (pending.current) return;
    pending.current = true;
    setRefreshing(true);
    try {
      const data = await getNotifications();
      setNotifications(data.notifications); setUnread(data.unread_count); setError(null);
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudieron cargar las notificaciones."); }
    finally { pending.current = false; setRefreshing(false); }
  }, []);
  useEffect(() => {
    void refresh();
    const timer = setInterval(() => { if (AppState.currentState === "active") void refresh(); }, 30000);
    const listener = AppState.addEventListener("change", state => { if (state === "active") void refresh(); });
    return () => { clearInterval(timer); listener.remove(); };
  }, [refresh]);
  const markRead = useCallback(async (id?: string) => {
    try {
      if (id) await markNotificationRead(id); else await markAllNotificationsRead();
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudo actualizar la notificación."); }
  }, [refresh]);
  return <InboxContext.Provider value={{ notifications, unread, error, refreshing, refresh, markRead }}>{children}</InboxContext.Provider>;
}
export function useInbox() {
  const inbox = useContext(InboxContext);
  if (!inbox) throw new Error("La bandeja de notificaciones no está disponible.");
  return inbox;
}
function NotificationList({ onClose, fullScreen = false }: { onClose?: () => void; fullScreen?: boolean }) {
  const { notifications, unread, error, refreshing, refresh, markRead } = useInbox();
  const router = useRouter();
  async function openNotification(item: Notification) {
    await markRead(item.id);
    onClose?.();
    const destination = item.data?.destination;
    if (destination === "transaction" && typeof item.data?.transaction_id === "string") {
      router.push({ pathname: "/(app)/transactions", params: { transactionId: item.data.transaction_id } });
    } else if (destination === "account" && typeof item.data?.account_id === "string") {
      router.push({ pathname: "/(app)/finance", params: { accountId: item.data.account_id } });
    }
  }
  return <View style={[styles.listContainer, fullScreen && styles.fullScreen]}>
    <View style={styles.titleRow}>
      <Text style={styles.title}>Notificaciones</Text>
      {onClose && <Pressable onPress={onClose} accessibilityRole="button" accessibilityLabel="Cerrar notificaciones"><Text style={styles.close}>×</Text></Pressable>}
    </View>
    {error && <Text accessibilityRole="alert" style={styles.error}>{error}</Text>}
    {unread > 0 && <Pressable onPress={() => void markRead()} style={styles.markAll}>
      <Text style={styles.action}>Marcar todas como leídas</Text>
    </Pressable>}
    <FlatList
      data={notifications}
      keyExtractor={item => item.id}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => void refresh()} tintColor={c.primaryLight} colors={[c.primaryLight]} />}
      ListEmptyComponent={<Text style={styles.empty}>No tienes notificaciones.</Text>}
      renderItem={({ item }) => <Pressable onPress={() => void openNotification(item)} accessibilityRole="button"
        accessibilityLabel={`${item.title}. ${item.is_read ? "Leída" : "Sin leer"}`}
        style={[styles.item, { borderColor: item.is_read ? c.border : c.primaryLight }]}>
        <Text style={styles.itemTitle}>{item.title}</Text>
        <Text style={styles.itemBody}>{item.body}</Text>
        <Text style={styles.itemDate}>{new Date(item.created_at).toLocaleString("es-VE", { timeZone: "America/Caracas" })}</Text>
      </Pressable>}
    />
  </View>;
}

export function NotificationBell() {
  const { unread } = useInbox();
  const [visible, setVisible] = useState(false);
  return <Pressable accessibilityRole="button" accessibilityLabel={`Notificaciones, ${unread} sin leer`}
    onPress={() => setVisible(true)}
    style={{ width: 48, height: 48, alignItems: "center", justifyContent: "center", marginRight: 8 }}>
    <Ionicons name="notifications-outline" size={25} color={c.primaryLight} />
    {unread > 0 && <View style={{ position: "absolute", right: 0, top: 3, backgroundColor: c.primary, borderRadius: 12, paddingHorizontal: 5 }}>
      <Text style={{ color: c.onPrimary, fontSize: 11, fontWeight: "700" }}>{unread > 99 ? "99+" : unread}</Text>
    </View>}
    <Modal visible={visible} transparent animationType="fade" onRequestClose={() => setVisible(false)}>
      <View style={styles.modalRoot}>
        <Pressable style={styles.backdrop} onPress={() => setVisible(false)} accessibilityLabel="Cerrar notificaciones" />
        <View style={styles.modalPanel}><NotificationList onClose={() => setVisible(false)} /></View>
      </View>
    </Modal>
  </Pressable>;
}

export function NotificationsPage() {
  return <NotificationList fullScreen />;
}

const styles = StyleSheet.create({
  modalRoot: { flex: 1, justifyContent: "flex-start", paddingTop: 74 },
  backdrop: { ...StyleSheet.absoluteFill, backgroundColor: "rgba(0, 0, 0, 0.62)" },
  modalPanel: { marginHorizontal: 14, height: "72%", backgroundColor: c.bg1, borderRadius: 16, padding: 18, borderWidth: 1, borderColor: c.borderMid },
  listContainer: { flex: 1, backgroundColor: c.bg1 },
  fullScreen: { padding: 20 },
  titleRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 16 },
  title: { color: c.textWhite, fontSize: 22, fontWeight: "700" },
  close: { color: c.primaryLight, fontSize: 30, lineHeight: 30 },
  error: { ...errorText, marginBottom: 10 },
  markAll: { paddingVertical: 8 },
  action: { color: c.primaryLight, fontWeight: "600" },
  empty: { color: c.textMuted, paddingTop: 12 },
  item: { backgroundColor: c.bg2, padding: 16, borderRadius: 12, marginBottom: 10, borderWidth: 1 },
  itemTitle: { color: c.text, fontWeight: "700" },
  itemBody: { color: c.textMuted, marginVertical: 8 },
  itemDate: { color: c.textDim },
});
