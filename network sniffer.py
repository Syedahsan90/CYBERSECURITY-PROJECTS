from scapy.all import sniff, IP, TCP, UDP, ICMP
import datetime

def packet_callback(packet):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")

    if IP in packet:
        src_ip  = packet[IP].src
        dst_ip  = packet[IP].dst
        length  = len(packet)

        protocol_name = "OTHER"
        extra_info    = ""

        if TCP in packet:
            protocol_name = "TCP"
            src_port = packet[TCP].sport
            dst_port = packet[TCP].dport
            flags    = packet[TCP].flags
            extra_info = f"Ports: {src_port} → {dst_port} | Flags: {flags}"

        elif UDP in packet:
            protocol_name = "UDP"
            src_port = packet[UDP].sport
            dst_port = packet[UDP].dport
            extra_info = f"Ports: {src_port} → {dst_port}"

        elif ICMP in packet:
            protocol_name = "ICMP"
            icmp_type = packet[ICMP].type
            extra_info = f"ICMP Type: {icmp_type}"

        print(f"[{timestamp}] {protocol_name:5s} | "
              f"{src_ip:>15s} → {dst_ip:<15s} | "
              f"Len: {length:4d} | {extra_info}")

if __name__ == "__main__":
    print("=" * 70)
    print("        NETWORK SNIFFER  –  Arch Technologies Internship")
    print("=" * 70)
    print("[INFO] Starting packet capture... Press Ctrl+C to stop\n")

    sniff(prn=packet_callback, count=0, store=False)